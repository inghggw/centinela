#!/usr/bin/env python3
"""Centinela: detecta indicios de riesgo en la contratación pública y abre expediente.

  python3 -I centinela.py --ambito ambitos/tolima.json
  python3 -I centinela.py --ambito ambitos/tolima.json --detector C01 --solo-nuevos

Qué hace, en orden:
  1. corre cada detector del catálogo contra datos.gov.co,
  2. congela cada indicio en expedientes/<clave>.json con la consulta, la fecha
     y el sha256 de la respuesta, para que sea reproducible por un tercero,
  3. compara contra estado.json y marca qué es nuevo,
  4. escribe un informe en markdown ordenado por severidad y valor.

Lo que NO hace, a propósito: concluir que hubo corrupción. La salida dice
"indicio" y trae pegado el dato que falta para confirmarlo. Ese dato es el
objeto del derecho de petición.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import socrata  # noqa: E402
from detectores import DETECTORES, PENDIENTES  # noqa: E402
from festivos import habiles_entre  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))
MARCAS_UT = ("UNION TEMPORAL", "UNIÓN TEMPORAL", "CONSORCIO", "U.T.", "UT ")


def ahora():
    return datetime.now(BOGOTA)


# ---------------------------------------------------------------- posprocesos

def _dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00").split(".")[0])
    except ValueError:
        return None


def pos_plazo_corto(filas, ambito):
    """C06: el cálculo de días se hace aquí porque fecha_de_publicacion_del va en
    hora local y fecha_de_recepcion_de también, pero otros campos del mismo
    dataset van en UTC; restarlas en SoQL invita a un error de cinco horas."""
    minimo = ambito.get("dias_habiles_minimos_oferta", 4)
    salida = []
    for f in filas:
        pub, cierre = _dt(f.get("fecha_de_publicacion_del")), _dt(f.get("fecha_de_recepcion_de"))
        if not pub or not cierre or cierre < pub:
            continue
        # El umbral se mide en días HÁBILES, que es lo único que cuenta para un
        # plazo legal. Reportar corridos infla el plazo y esconde justo los casos
        # que importan: un proceso publicado a las 17:39 de un jueves y cerrado el
        # martes sale con "4,72 días" cuando en realidad tuvo 3 hábiles, y uno de
        # ellos empezó con la jornada ya terminada.
        habiles = habiles_entre(pub.date(), cierre.date())
        if habiles < minimo:
            f["dias_habiles_para_ofertar"] = habiles
            f["dias_corridos_para_ofertar"] = round((cierre - pub).total_seconds() / 86400, 2)
            f["publicado_fuera_de_jornada"] = pub.hour >= 17 or pub.hour < 7
            salida.append(f)
    salida.sort(key=lambda f: (f["dias_habiles_para_ofertar"], f["dias_corridos_para_ofertar"]))
    return salida


POSPROCESOS = {"plazo_corto": pos_plazo_corto}


# ------------------------------------------------------------- enriquecimiento

def enriquecer_c01(hallazgo, ambito):
    """Trae los proveedores detrás del representante legal y separa UT/consorcios.

    Sin esto el detector es inservible: el primer resultado de Tolima 2026 fue un
    representante de cuatro uniones temporales con 54 mil millones, que es un
    patrón legítimo y frecuente en obra pública. La anomalía real es el mismo
    representante detrás de varias sociedades que compiten entre sí.
    """
    d = hallazgo["datos"]
    filas, meta = socrata.consultar(
        "jbjy-vk9h",
        socrata.soql(
            select=(
                "proveedor_adjudicado,documento_proveedor,referencia_del_contrato,"
                "modalidad_de_contratacion,tipo_de_contrato,valor_del_contrato,"
                "fecha_de_firma,nombre_ordenador_del_gasto,objeto_del_contrato,urlproceso"
            ),
            where=(
                f"nit_entidad='{d['nit_entidad']}' AND "
                f"identificaci_n_representante_legal='{d['identificaci_n_representante_legal']}' "
                f"AND fecha_de_firma between '{ambito['desde']}' and '{ambito['hasta']}'"
            ),
            order="valor_del_contrato DESC",
            limit=40,
        ),
    )
    hallazgo["detalle"] = filas
    hallazgo["evidencia"].append(meta)

    nombres = {(f.get("proveedor_adjudicado") or "").upper() for f in filas}
    uts = [n for n in nombres if any(m in n for m in MARCAS_UT)]
    sociedades = [n for n in nombres if n and n not in uts]
    hallazgo["datos"]["proveedores_ut"] = len(uts)
    hallazgo["datos"]["proveedores_sociedad"] = len(sociedades)

    if len(sociedades) > 1:
        hallazgo["severidad"] = "alta"
        hallazgo["nota"] = (
            f"{len(sociedades)} sociedades distintas —ninguna unión temporal ni "
            "consorcio— comparten representante legal en la misma entidad. Este es el "
            "caso que importa: dos personas jurídicas que pueden competir entre sí "
            "dirigidas por la misma persona."
        )
    elif uts:
        plural = "uniones temporales o consorcios" if len(uts) > 1 else "unión temporal o consorcio"
        hallazgo["severidad"] = "baja"
        hallazgo["nota"] = (
            f"{len(uts)} {plural} y {len(sociedades)} sociedad(es) con representante "
            "común. Patrón legítimo y frecuente en obra pública: el representante de "
            "una UT suele ser el de la sociedad que la lidera. Solo vale mirarlo si "
            "además hubo un solo oferente en esos procesos (cruzar con C05)."
        )
    return hallazgo


ENRIQUECEDORES = {"C01": enriquecer_c01}


# -------------------------------------------------------------------- motor

def correr_detector(det, ambito):
    params = socrata.soql(**det["consulta"](ambito))

    # Entidades fuera de alcance por conflicto de interés. Denunciar a una entidad
    # de la que uno es contratista deja al denunciante como sospechoso evidente
    # aunque el escrito sea anónimo, y pone en juego su ingreso. Se excluyen de
    # raíz para que no aparezcan en el informe y no haya que decidirlo caso a caso
    # con el hallazgo delante, que es cuando se decide mal.
    excluir = ambito.get("excluir_nits") or []
    if excluir:
        lista = ",".join(f"'{n}'" for n in excluir)
        params["$where"] = f"({params['$where']}) AND nit_entidad NOT IN ({lista})"

    filas, meta = socrata.consultar(det["dataset"], params)
    # Se guarda antes del posproceso: C06 filtra en Python y, si se midiera
    # después, un detector truncado parecería completo.
    crudas = len(filas)

    if det.get("posproceso"):
        filas = POSPROCESOS[det["posproceso"]](filas, ambito)

    hallazgos = []
    for f in filas:
        hallazgos.append(
            {
                "detector": det["id"],
                "nombre": det["nombre"],
                "severidad": det["severidad"],
                "clave": det["clave"](f),
                "datos": f,
                "hipotesis": det["hipotesis"],
                "norma": det["norma"],
                "falsos_positivos": det["falsos_positivos"],
                "que_pedir": det["que_pedir"],
                "competente": det["competente"],
                "ambito": {k: ambito[k] for k in ("nombre", "desde", "hasta")},
                "detectado_en": ahora().isoformat(),
                "evidencia": [meta],
            }
        )

    enr = ENRIQUECEDORES.get(det["id"])
    if enr:
        for h in hallazgos[: ambito.get("enriquecer_top", 15)]:
            try:
                enr(h, ambito)
            except Exception as e:  # noqa: BLE001
                h["nota"] = f"enriquecimiento falló: {e}"
    return hallazgos, crudas


def valor(h):
    for k in ("valor_total", "valor_del_contrato", "precio_base"):
        if k in h["datos"]:
            try:
                return float(h["datos"][k])
            except (TypeError, ValueError):
                pass
    return 0.0


ORDEN_SEV = {"alta": 0, "media": 1, "baja": 2}


def cruzar(hallazgos):
    """Escala los indicios que coinciden sobre el mismo proceso, proveedor o entidad.

    Esta es la parte que distingue una herramienta de seis consultas sueltas. Un
    plazo corto, por sí solo, se explica con la premura de fin de vigencia; un
    plazo corto CON un solo oferente sobre ocho mil millones ya no se explica
    igual. La primera corrida sobre Tolima 2026 dejó ese caso enterrado en
    severidad media porque nada miraba las coincidencias.
    """
    por_proceso, por_proveedor, por_entidad = {}, {}, {}
    for h in hallazgos:
        d = h["datos"]
        if d.get("id_del_proceso"):
            por_proceso.setdefault(d["id_del_proceso"], []).append(h)
        prov = d.get("documento_proveedor")
        if prov and prov not in ("No Definido", "Sin Descripcion"):
            por_proveedor.setdefault((d.get("nit_entidad"), prov), []).append(h)
        if d.get("nit_entidad"):
            por_entidad.setdefault(d["nit_entidad"], []).append(h)

    cruces = []
    for grupos, etiqueta in ((por_proceso, "proceso"), (por_proveedor, "proveedor")):
        for llave, hs in grupos.items():
            dets = sorted({h["detector"] for h in hs})
            if len(dets) < 2:
                continue
            for h in hs:
                h["severidad"] = "alta"
                otros = [x for x in dets if x != h["detector"]]
                h["nota"] = (
                    f"CRUCE: este mismo {etiqueta} también aparece en "
                    f"{', '.join(otros)}. Dos detectores independientes coincidiendo "
                    "pesa mucho más que cualquiera por separado."
                ) + (" " + h["nota"] if h.get("nota") else "")
            cruces.append(
                {
                    "tipo": etiqueta,
                    "llave": llave if isinstance(llave, str) else "|".join(str(x) for x in llave),
                    "detectores": dets,
                    "entidad": hs[0]["datos"].get("nombre_entidad")
                    or hs[0]["datos"].get("entidad"),
                    "valor": max(valor(h) for h in hs),
                }
            )
    cruces.sort(key=lambda c: -c["valor"])

    ranking = sorted(
        (
            {
                "nit": nit,
                "entidad": hs[0]["datos"].get("nombre_entidad") or hs[0]["datos"].get("entidad"),
                "detectores": sorted({h["detector"] for h in hs}),
                "indicios": len(hs),
                "valor_expuesto": sum(valor(h) for h in hs),
            }
            for nit, hs in por_entidad.items()
        ),
        key=lambda r: (-len(r["detectores"]), -r["valor_expuesto"]),
    )
    return cruces, ranking


def pesos(n):
    return f"${n:,.0f}".replace(",", ".")


def informe(hallazgos, ambito, nuevos, cruces, ranking, truncados):
    L = []
    L.append(f"# Centinela — {ambito['nombre']}")
    L.append("")
    L.append(f"Corrida: {ahora().strftime('%Y-%m-%d %H:%M')} (Bogotá)  ")
    L.append(f"Periodo analizado: {ambito['desde'][:10]} a {ambito['hasta'][:10]}  ")
    L.append(f"Indicios: **{len(hallazgos)}** · nuevos desde la última corrida: **{len(nuevos)}**")
    L.append("")
    L.append(
        "> Cada línea es un **indicio reproducible**, no una acusación. La consulta exacta "
        "que lo produjo está en `expedientes/`. Antes de denunciar hay que leer los falsos "
        "positivos del detector y pedir el documento que falta."
    )
    L.append("")

    if truncados:
        L.append(
            "⚠️ **Resultados truncados en " + ", ".join(truncados) + ".** Esos detectores "
            "devolvieron exactamente el límite de filas, así que hay más casos de los que se "
            "ven. Subir `limite` en el ámbito o acotar el periodo."
        )
        L.append("")

    if cruces:
        L.append("## Lo primero: donde coinciden dos detectores")
        L.append("")
        L.append(
            "Un indicio aislado casi siempre tiene explicación inocente. Dos detectores "
            "independientes sobre el mismo proceso o el mismo proveedor es lo que vale la "
            "pena trabajar primero."
        )
        L.append("")
        for c in cruces[:15]:
            L.append(
                f"- **{c['entidad']}** — {c['tipo']} `{c['llave']}` → "
                f"**{' + '.join(c['detectores'])}** · {pesos(c['valor'])}"
            )
        L.append("")

    if ranking:
        L.append("## Entidades por número de detectores distintos")
        L.append("")
        L.append("| Entidad | NIT | Detectores | Indicios | Valor expuesto |")
        L.append("| --- | --- | --- | ---: | ---: |")
        for r in ranking[:15]:
            L.append(
                f"| {r['entidad']} | {r['nit']} | {' '.join(r['detectores'])} | "
                f"{r['indicios']} | {pesos(r['valor_expuesto'])} |"
            )
        L.append("")
        L.append(
            "_El valor expuesto es la suma de lo señalado por los detectores, no plata "
            "perdida: un mismo contrato puede contarse en dos filas y la mayoría de los "
            "indicios se caen al verificarlos. Sirve para priorizar, no para titular._"
        )
        L.append("")

    por_det = {}
    for h in hallazgos:
        por_det.setdefault(h["detector"], []).append(h)

    for did in sorted(por_det, key=lambda d: ORDEN_SEV[min(
        (x["severidad"] for x in por_det[d]), key=lambda s: ORDEN_SEV[s])]):
        hs = sorted(por_det[did], key=lambda h: (ORDEN_SEV[h["severidad"]], -valor(h)))
        d0 = hs[0]
        L.append(f"## {did} — {d0['nombre']} ({len(hs)})")
        L.append("")
        L.append(f"**Hipótesis.** {d0['hipotesis']}")
        L.append("")
        L.append(f"**Falsos positivos.** {d0['falsos_positivos']}")
        L.append("")
        for h in hs[:25]:
            d = h["datos"]
            ent = d.get("nombre_entidad") or d.get("entidad") or "?"
            quien = (
                d.get("nombre_representante_legal")
                or d.get("proveedor_adjudicado")
                or d.get("nombre_del_procedimiento", "")[:70]
                or "?"
            )
            marca = "NUEVO · " if h["clave"] in nuevos else ""
            L.append(f"- **[{h['severidad']}] {marca}{ent}** — {quien}")
            bits = []
            if d.get("contratos"):
                bits.append(f"{d['contratos']} contratos")
            if d.get("proveedores"):
                bits.append(f"{d['proveedores']} proveedores")
            if valor(h):
                bits.append(pesos(valor(h)))
            if d.get("dias_habiles_para_ofertar") is not None:
                bits.append(
                    f"{d['dias_habiles_para_ofertar']} días HÁBILES para ofertar "
                    f"({d['dias_corridos_para_ofertar']} corridos)"
                )
                if d.get("publicado_fuera_de_jornada"):
                    bits.append("publicado fuera de la jornada laboral")
            if d.get("respuestas_al_procedimiento"):
                bits.append(f"{d['respuestas_al_procedimiento']} oferta(s)")
            if bits:
                L.append(f"  - {' · '.join(bits)}")
            if h.get("nota"):
                L.append(f"  - _{h['nota']}_")
            url = d.get("urlproceso")
            if isinstance(url, dict) and url.get("url"):
                L.append(f"  - [ver en SECOP]({url['url']})")
            L.append(f"  - expediente: `{h['clave'].replace('|', '_')}.json`")
        if len(hs) > 25:
            L.append(f"- … y {len(hs) - 25} más en los expedientes.")
        L.append("")
        L.append(f"**Qué pedir por petición.** {d0['que_pedir']}")
        L.append("")
        L.append(f"**Competente.** {d0['competente']}")
        L.append("")
        L.append(f"**Norma aplicable si se confirma.** {d0['norma']}")
        L.append("")

    if PENDIENTES:
        L.append("## Detectores diseñados y no activos")
        L.append("")
        for k, v in PENDIENTES.items():
            L.append(f"- **{k}** — {v}")
        L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ambito", required=True)
    ap.add_argument("--detector", action="append", help="correr solo estos (repetible)")
    ap.add_argument("--solo-nuevos", action="store_true", help="salir 0 y callar si no hay nuevos")
    ap.add_argument("--alertar", metavar="TARGET", help="enviar resumen por Telegram a este chat")
    a = ap.parse_args()

    ambito = json.load(open(a.ambito, encoding="utf-8"))
    salida = os.path.join(BASE, "salida", ambito["slug"])
    os.makedirs(os.path.join(salida, "expedientes"), exist_ok=True)

    ruta_estado = os.path.join(salida, "estado.json")
    estado = json.load(open(ruta_estado, encoding="utf-8")) if os.path.exists(ruta_estado) else {}
    vistos = set(estado.get("claves", []))

    pedidos = a.detector or [d["id"] for d in DETECTORES]
    hallazgos, fallos, truncados = [], [], []
    for det in DETECTORES:
        if det["id"] not in pedidos:
            continue
        try:
            hs, crudas = correr_detector(det, ambito)
            hallazgos.extend(hs)
            # El detector devolvió justo el límite: casi seguro hay más y el
            # informe estaría mintiendo por omisión si no lo dice.
            if crudas >= det["consulta"](ambito).get("limit", 10**9):
                truncados.append(det["id"])
            print(f"  {det['id']}: {len(hs)} indicios", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            fallos.append(f"{det['id']}: {e}")
            print(f"  {det['id']}: FALLÓ — {e}", file=sys.stderr)

    cruces, ranking = cruzar(hallazgos)
    nuevos = {h["clave"] for h in hallazgos} - vistos

    for h in hallazgos:
        p = os.path.join(salida, "expedientes", h["clave"].replace("|", "_") + ".json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(h, fh, ensure_ascii=False, indent=1)

    md = informe(hallazgos, ambito, nuevos, cruces, ranking, truncados)
    with open(os.path.join(salida, "informe.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(os.path.join(salida, "cruces.json"), "w", encoding="utf-8") as fh:
        json.dump({"cruces": cruces, "ranking": ranking}, fh, ensure_ascii=False, indent=1)

    with open(ruta_estado, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "ultima_corrida": ahora().isoformat(),
                "claves": sorted({h["clave"] for h in hallazgos} | vistos),
                "fallos": fallos,
            },
            fh,
            ensure_ascii=False,
            indent=1,
        )

    if a.alertar and nuevos:
        altas = [h for h in hallazgos if h["clave"] in nuevos and h["severidad"] == "alta"]
        texto = (
            f"*Centinela · {ambito['nombre']}*\n"
            f"{len(nuevos)} indicios nuevos ({len(altas)} de severidad alta).\n"
            f"Informe: `{os.path.join(salida, 'informe.md')}`"
        )
        subprocess.run(
            ["openclaw", "message", "send", "--channel", "telegram",
             "--target", a.alertar, "--message", texto],
            check=False,
        )

    if a.solo_nuevos and not nuevos:
        return 0
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
