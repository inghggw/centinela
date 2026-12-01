#!/usr/bin/env python3
"""Prepara los envíos del boletín, uno por destinatario. **No envía nada.**

  python3 -I distribuir.py --boletin /tmp/b.md --json /tmp/b.json \\
      --destinatarios destinatarios.local.json --feed https://ORG.github.io/centinela
  python3 -I distribuir.py --tablero
  python3 -I distribuir.py --marcar-enviado cuestion-publica --fecha 2026-11-29

Que no envíe es la decisión de diseño, no una limitación pendiente de resolver.
Hay cuatro razones y ninguna es la pereza:

1. **Un correo masivo idéntico a veinte redacciones no se publica: se archiva.**
   Una redacción recibe decenas de boletines de prensa al día y los descarta por
   oficio. Lo que mueve a un periodista de datos es un mensaje que demuestra que
   leyó lo que él publica. Y hay un efecto peor: cuando veinte medios reciben lo
   mismo, ninguno lo siente suyo y ninguno lo trabaja — mientras uno solo con
   primicia sí lo saca. Difundir a todos es la forma más confiable de que nadie
   publique.

2. **Las direcciones de los periodistas son datos personales.** La Ley 1581 de
   2012 somete su tratamiento a autorización previa del titular; recolectar
   correos de personas naturales de sus perfiles para meterlos en una lista de
   envío automático es tratamiento sin autorización, y le da a cualquiera un
   motivo legítimo para atacar el proyecto en vez de los hechos. Por eso este
   script solo prepara envíos a **canales institucionales que el propio medio
   publicó para recibir información** (`prensa@`, `denuncias@`), a **canales
   oficiales de entidades** y a quien **se suscribió**. Lo exige, no lo sugiere.

3. **Un envío automático y repetido mata la cuenta que más necesitas cuidar.**
   Todo proveedor de correo trata el envío masivo desde una cuenta nueva como
   abuso: la cuenta cae, y con ella la identidad del proyecto. Además cada
   mensaje viaja con la IP del servidor, el hostname y una regularidad horaria
   de máquina: la misma huella que ya se filtró una vez en el committer de git.

4. **Automatizar el disparo es automatizar el error.** El proyecto ya produjo un
   falso positivo real (un representante que resultó ser un patrón legítimo de
   uniones temporales). Un humano que lee antes de enviar lo caza; una tubería
   que envía sola, no — y un correo enviado no se puede retirar.

Entonces, qué sí se automatiza: **todo lo demás.** Lo mecánico y lo que se
olvida. El empaquetado, el texto base distinto por tipo de destinatario, la
auditoría de cada mensaje antes de que salga, el libro de quién recibió qué y
cuándo, y el reloj de a quién hay que insistirle. Queda un solo gesto humano, el
único que de verdad requiere criterio: leer y pulsar enviar.

Y el canal de difusión en masa existe, pero es de jalar y no de empujar:
`feed.py` publica el sitio y el Atom del que cualquiera se entera sin que le
escribas. Si algún día hay una lista de suscriptores de verdad, se monta con
**listmonk** (software libre, autoalojado, con doble confirmación y baja
automática), no con un remitente propio.

Roles, y por qué son tres:
  exclusiva  un solo medio por ciclo, dossier completo y mensaje personalizado.
             Exige el campo `cobertura`: una nota suya que el mensaje cita. Sin
             eso el envío es un boletín de prensa más y no se prepara.
  aviso      los demás medios: nota corta que apunta al canal público, sin
             adjuntos. No compite con la primicia y deja la puerta abierta.
  autoridad  contralorías, personerías, veedurías: no es prensa, es el escrito
             que abre término. Genera entrada en el libro de radicados.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))
LIBRO = os.path.join(BASE, "distribucion.jsonl")

# Bases legítimas de contacto. Cualquier otra cosa —un correo personal sacado de
# LinkedIn, de una firma de artículo o de una base comprada— no pasa.
BASES = {
    "canal_publicado": "canal que el propio medio publica para recibir información",
    "directorio_oficial": "canal oficial de una entidad pública",
    "opt_in": "pidió expresamente recibirlo",
}

MSG_EXCLUSIVA = """Asunto: {asunto}

{saludo}

Le escribo porque {cobertura}

Encontré en los datos abiertos de SECOP II un patrón que creo que le interesa, y se lo
mando primero a {medio} antes de publicarlo en el canal abierto del proyecto:

{resumen}

Tres cosas para que pueda decidir rápido si vale su tiempo:

1. Todo sale del portal oficial de datos abiertos, datos.gov.co, de los conjuntos
   p6dx-8zbt y jbjy-vk9h. Consulta libre, sin registro y sin clave.
2. Cada hecho trae el comando exacto que lo reproduce. No tiene que creerme nada:
   puede verificarlo usted o su equipo en minutos. El método es software libre y está
   en {repo}.
3. Ninguno de los puntos afirma que haya una irregularidad. Son hechos que la propia
   entidad reportó y cuya combinación amerita que alguien con poder de requerir el
   expediente lo requiera. Si al verificar resulta que todo está en orden, eso también
   es un resultado y me interesa saberlo.

{ventana}

Queda adjunto el boletín completo ({n_puntos} punto(s)) y los mismos datos en JSON para
que su equipo los cruce con lo que ya tenga.

{firma}
"""

MSG_AVISO = """Asunto: {asunto}

{saludo}

Mantengo un seguimiento automatizado a la contratación pública con los datos abiertos de
SECOP II, y lo publico abierto para que cualquiera lo verifique o lo use:

  {feed}

El boletín de {fecha} tiene {n_puntos} punto(s). Si les sirve seguirlo sin tener que
revisar nada a mano, hay feed Atom y los datos en JSON en esa misma dirección.

Los hechos vienen del portal oficial datos.gov.co y cada uno trae el comando que lo
reproduce. Ninguno afirma que exista una irregularidad: son hechos reportados por las
propias entidades cuya combinación amerita verificación.

Si algún caso les interesa a fondo, con gusto les paso el detalle y el método.

{firma}
"""

MSG_AUTORIDAD = """{destinatario}

Asunto: {asunto}

Respetados señores:

En ejercicio del derecho de petición (artículo 23 de la Constitución y Ley 1755 de 2015)
y del deber de denuncia, pongo en su conocimiento los siguientes hechos, obtenidos del
portal oficial de datos abiertos del Estado colombiano, datos.gov.co, conjuntos SECOP II
"Procesos de Contratación" (p6dx-8zbt) y "Contratos Electrónicos" (jbjy-vk9h):

{resumen}

Los hechos descritos provienen del reporte que las propias entidades contratantes
hicieron a SECOP II y son de consulta pública. Esta comunicación no afirma la existencia
de irregularidad, delito ni responsabilidad de persona alguna: solicita que la entidad
competente verifique si la combinación de hechos descrita corresponde a una actuación
ajustada a la ley.

{ventana}

SOLICITUD CONCRETA

1. Requerir a la entidad contratante el expediente contractual completo de los procesos
   relacionados.
2. Verificar el cumplimiento de los principios de selección objetiva, publicidad y libre
   concurrencia (Ley 80 de 1993, art. 24 y 29; Ley 1150 de 2007, art. 5).
3. En los procesos que aún no se han adjudicado, evaluar la procedencia de medidas
   preventivas, mientras una actuación suya todavía puede evitar el daño en lugar de
   documentarlo.
4. Informarme el radicado asignado y las actuaciones adelantadas.

Para notificaciones recibo en: {notificaciones}

El método que produjo este documento es software libre y está publicado, de modo que esa
verificación la puede hacer cualquier persona de forma independiente: {repo}

{firma}
"""


def pesos(n):
    try:
        return "$" + f"{float(n):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return str(n)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:48]


def resumen_puntos(puntos, max_puntos=5):
    """Resumen en texto plano de los puntos, para el cuerpo del mensaje.

    Solo campos que ya pasaron por la lista blanca de `boletin.py`. Este script
    no toca los expedientes internos: lee lo que el boletín ya declaró
    publicable, para que no haya una segunda puerta de salida con otras reglas.
    """
    L = []
    for p in puntos[:max_puntos]:
        cab = f"  • {p.get('entidad') or 'entidad no identificada'}"
        if p.get("referencia"):
            cab += f" — {p['referencia']}"
        L.append(cab)
        if p.get("valor"):
            L.append(f"    Valor: {pesos(p['valor'])}")
        for etiq in ("Modalidad", "Ofertas recibidas", "Días hábiles para ofertar",
                     "Cierre de ofertas", "Proveedor", "Contratos"):
            if etiq in p.get("campos", {}):
                L.append(f"    {etiq}: {p['campos'][etiq]}")
        if p.get("sin_adjudicar"):
            L.append("    Cerrado y SIN ADJUDICAR todavía")
        d = p.get("dias_habiles_para_el_cierre")
        if d is not None:
            L.append(f"    Plazo de ofertas abierto: faltan {d} día(s) hábil(es)")
        if p.get("url_secop"):
            L.append(f"    {p['url_secop']}")
        if p.get("reproducir"):
            L.append(f"    Reproducir: {p['reproducir']}")
        L.append("")
    if len(puntos) > max_puntos:
        L.append(f"  (y {len(puntos) - max_puntos} punto(s) más en el boletín adjunto)")
    return "\n".join(L)


def ventana(puntos):
    """La frase que convierte el boletín en algo urgente, si lo es.

    Un plazo que todavía corre es lo único que distingue un hallazgo de un dato
    histórico, y es lo primero que un editor y un contralor necesitan ver.
    """
    abiertos = [p for p in puntos if p.get("dias_habiles_para_el_cierre") is not None]
    sin_adj = [p for p in puntos if p.get("sin_adjudicar")]
    if abiertos:
        d = min(p["dias_habiles_para_el_cierre"] for p in abiertos)
        return (f"POR QUÉ AHORA: {len(abiertos)} de estos procesos tienen el plazo de ofertas "
                f"todavía abierto; al más próximo le faltan {d} día(s) hábil(es). Una "
                "verificación a tiempo puede evitar el daño en lugar de documentarlo.")
    if sin_adj:
        return (f"POR QUÉ AHORA: {len(sin_adj)} de estos procesos ya cerraron pero NO se han "
                "adjudicado. Mientras no haya adjudicación, una actuación sigue siendo "
                "preventiva y no solo resarcitoria.")
    return ("Ninguno de los procesos tiene plazo abierto, de modo que esto es documentación y "
            "no una urgencia.")


def auditar(ruta, permitidas=(), esperados=(), publico=True):
    """Audita un texto antes de que salga. Devuelve (sin_graves, detalle).

    Los mensajes a prensa y a autoridad son documentos de la vía pública: van
    firmados, citan el repositorio y explican el método. Por eso `--publico`.
    Lo que no se perdona es lo otro: una acusación, un dato personal suelto o
    una URL que no sea del proyecto. Si alguna vez se prepara un envío de la vía
    anónima, se llama con publico=False y la vara vuelve a subir.
    """
    rev = os.path.join(BASE, "revisar-escrito.py")
    if not os.path.exists(rev):
        return True, "falta revisar-escrito.py"
    cmd = [sys.executable, "-I", rev, ruta]
    for s in esperados:
        if s:
            cmd += ["--permitir", s]
    if publico:
        cmd.append("--publico")
        for u in permitidas:
            if u:
                cmd += ["--repo", u]
    else:
        cmd.append("--tolerante")
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode < 2, (r.stdout + r.stderr).strip()


def libro_leer():
    if not os.path.exists(LIBRO):
        return []
    filas = []
    for linea in open(LIBRO, encoding="utf-8"):
        linea = linea.strip()
        if linea:
            try:
                filas.append(json.loads(linea))
            except json.JSONDecodeError:
                pass
    return filas


def libro_escribir(filas):
    with open(LIBRO, "w", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")


def tablero():
    filas = libro_leer()
    if not filas:
        print("El libro de distribución está vacío.")
        return 0
    hoy = datetime.now(BOGOTA).date()
    print(f"{'FECHA':<12} {'DESTINATARIO':<26} {'ROL':<10} ESTADO")
    print("-" * 78)
    pendientes = 0
    for f in sorted(filas, key=lambda x: (x["fecha"], x["slug"])):
        if f.get("enviado"):
            est = f"enviado {f['enviado']}"
            dias = (hoy - datetime.fromisoformat(f["enviado"]).date()).days
            if f["rol"] == "exclusiva" and not f.get("respondio") and dias >= 5:
                est += f" · {dias} días sin respuesta — liberar la primicia"
            elif f["rol"] == "autoridad" and not f.get("radicado"):
                est += " · sin número de radicado anotado"
        else:
            est = "PREPARADO, SIN ENVIAR"
            pendientes += 1
        print(f"{f['fecha']:<12} {f['slug']:<26} {f['rol']:<10} {est}")
    print()
    if pendientes:
        print(f"{pendientes} paquete(s) preparados que nadie ha enviado todavía.")
    print("Marcar: python3 -I distribuir.py --marcar-enviado <slug> --fecha <AAAA-MM-DD>")
    return 0


def marcar(slug_dest, fecha, radicado):
    filas = libro_leer()
    hoy = datetime.now(BOGOTA).date().isoformat()
    n = 0
    for f in filas:
        if f["slug"] == slug_dest and (not fecha or f["fecha"] == fecha):
            f["enviado"] = hoy
            if radicado:
                f["radicado"] = radicado
            n += 1
    libro_escribir(filas)
    print(f"{n} entrada(s) marcadas como enviadas el {hoy}.")
    if n:
        print("Si abrió término (autoridad), anótalo también en el reloj jurídico:")
        print("  python3 -I seguimiento.py --radicar <archivo.json>")
    return 0 if n else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boletin", help="boletín en Markdown ya generado y revisado")
    ap.add_argument("--json", dest="datos", help="el mismo boletín en JSON")
    ap.add_argument("--destinatarios", default=os.path.join(BASE, "destinatarios.local.json"))
    ap.add_argument("--feed", default="", help="URL del canal público (feed.py)")
    ap.add_argument("--repo", default="<URL-DEL-REPOSITORIO>")
    ap.add_argument("--salida", default="", help="carpeta de los paquetes; por omisión salida/distribucion")
    ap.add_argument("--max-avisos", type=int, default=8,
                    help="tope de avisos por ciclo; más que esto ya es un envío masivo")
    ap.add_argument("--tablero", action="store_true")
    ap.add_argument("--marcar-enviado", default="")
    ap.add_argument("--fecha", default="")
    ap.add_argument("--radicado", default="")
    a = ap.parse_args()

    if a.tablero:
        return tablero()
    if a.marcar_enviado:
        return marcar(a.marcar_enviado, a.fecha, a.radicado)
    if not (a.boletin and a.datos):
        ap.error("se requieren --boletin y --json (o --tablero / --marcar-enviado)")

    if not os.path.exists(a.destinatarios):
        print(f"no existe {a.destinatarios}", file=sys.stderr)
        print("Copia destinatarios.json.ejemplo y llénalo. Lee primero", file=sys.stderr)
        print("plantillas/08-distribucion.md: la regla del canal publicado no es opcional.",
              file=sys.stderr)
        return 1

    permitidas = [a.repo, a.feed]
    ok, salida_rev = auditar(a.boletin, permitidas)
    if not ok:
        print(salida_rev, file=sys.stderr)
        print("\nNo preparo nada: el auditor encontró algo en el boletín.", file=sys.stderr)
        return 1

    datos = json.load(open(a.datos, encoding="utf-8"))
    puntos = datos.get("puntos", [])
    if not puntos:
        print("El boletín no tiene puntos publicables. Nada que distribuir.", file=sys.stderr)
        return 1
    fecha = datos.get("fecha") or datetime.now(BOGOTA).date().isoformat()

    cfg = json.load(open(a.destinatarios, encoding="utf-8"))
    firma = cfg.get("firma", "[FIRMA PENDIENTE — define quién firma antes de enviar]")
    # Un escrito a autoridad sin dirección de notificaciones no abre término: no
    # hay a quién notificar, así que no corren los 10 días ni opera el silencio
    # positivo. Es el dato que convierte el escrito en reloj.
    notif = cfg.get("notificaciones", "")
    asunto_base = cfg.get("asunto", f"Contratación pública — boletín del {fecha}")
    dests = cfg.get("destinatarios", [])

    raiz = a.salida or os.path.join(BASE, "salida", "distribucion", fecha)
    res_txt = resumen_puntos(puntos)
    vent = ventana(puntos)

    rechazados, preparados, avisos = [], [], 0
    exclusivas = [d for d in dests if d.get("rol") == "exclusiva" and d.get("activo", True)]
    if len(exclusivas) > 1:
        print("Hay más de un destinatario con rol 'exclusiva':", file=sys.stderr)
        for d in exclusivas:
            print(f"  - {d.get('nombre')}", file=sys.stderr)
        print("\nUna primicia ofrecida a dos medios a la vez no es una primicia, y el que se",
              file=sys.stderr)
        print("entera deja de confiar en la fuente. Deja uno y pasa los demás a 'aviso'.",
              file=sys.stderr)
        return 1

    for d in dests:
        nombre = d.get("nombre", "sin nombre")
        s = d.get("slug") or slug(nombre)
        if not d.get("activo", True):
            continue
        rol = d.get("rol", "aviso")
        base = d.get("base")
        canal = d.get("canal", "")

        if base not in BASES:
            rechazados.append((nombre, "sin base de contacto legítima "
                                       f"(base={base!r}); contacto manual, no automatizable"))
            continue
        if not canal:
            rechazados.append((nombre, "no tiene canal anotado"))
            continue
        if rol == "autoridad" and not notif:
            rechazados.append((nombre, "falta 'notificaciones' en el archivo de destinatarios: "
                                       "un escrito sin dirección de notificación no abre "
                                       "término y la entidad puede archivarlo sin responder"))
            continue
        if rol == "exclusiva" and not d.get("cobertura"):
            rechazados.append((nombre, "rol 'exclusiva' sin campo 'cobertura': un mensaje que "
                                       "no demuestra haber leído al medio es boletín de prensa"))
            continue
        if rol == "aviso":
            avisos += 1
            if avisos > a.max_avisos:
                rechazados.append((nombre, f"supera el tope de {a.max_avisos} avisos por ciclo"))
                continue

        saludo = d.get("saludo") or f"Buen día, equipo de {nombre}:"
        if rol == "exclusiva":
            cuerpo = MSG_EXCLUSIVA.format(
                asunto=d.get("asunto") or f"{asunto_base} — primero para ustedes",
                saludo=saludo, cobertura=d["cobertura"], medio=nombre, resumen=res_txt,
                repo=a.repo, ventana=vent, n_puntos=len(puntos), firma=firma)
        elif rol == "autoridad":
            cuerpo = MSG_AUTORIDAD.format(
                destinatario=d.get("tratamiento") or nombre,
                asunto=d.get("asunto") or asunto_base, resumen=res_txt, ventana=vent,
                repo=a.repo, firma=firma,
                notificaciones=notif or "[PENDIENTE: sin direccion de notificaciones el "
                                        "escrito no abre termino legal]")
        else:
            if not a.feed:
                rechazados.append((nombre, "rol 'aviso' necesita --feed: el aviso apunta al "
                                           "canal público, no adjunta el dossier"))
                continue
            cuerpo = MSG_AVISO.format(
                asunto=d.get("asunto") or asunto_base, saludo=saludo, feed=a.feed,
                fecha=fecha, n_puntos=len(puntos), firma=firma)

        carpeta = os.path.join(raiz, f"{rol}-{s}")
        os.makedirs(carpeta, exist_ok=True)
        ruta_msg = os.path.join(carpeta, "mensaje.txt")
        with open(ruta_msg, "w", encoding="utf-8") as fh:
            fh.write(cuerpo)

        ok_msg, det = auditar(ruta_msg, permitidas, [notif, canal])
        if rol in ("exclusiva", "autoridad"):
            import shutil
            shutil.copyfile(a.boletin, os.path.join(carpeta, "boletin.md"))
            shutil.copyfile(a.datos, os.path.join(carpeta, "datos.json"))

        with open(os.path.join(carpeta, "INSTRUCCIONES.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"""DESTINATARIO: {nombre}
CANAL:        {canal}
BASE:         {base} — {BASES[base]}
ROL:          {rol}
AUDITORÍA:    {"limpio" if ok_msg else "CON HALLAZGOS, revísalo antes de enviar"}

Este paquete NO se ha enviado. Lo envías tú, a mano, por el canal de arriba.

Antes de enviar:
  1. Lee mensaje.txt completo. Si no te lo creerías viniendo de un desconocido, reescríbelo.
  2. Verifica que el canal sigue siendo el que el destinatario publica hoy.
  3. {"Adjunta boletin.md y datos.json." if rol in ("exclusiva", "autoridad") else "NO adjuntes nada: el aviso apunta al canal público."}
  4. Si firmas, que sea la cara institucional acordada (ver plantillas/07).

Después de enviar:
  python3 -I distribuir.py --marcar-enviado {s} --fecha {fecha}
{"  python3 -I seguimiento.py --radicar <archivo.json>   # abre término legal" if rol == "autoridad" else ""}
""")
        if not ok_msg and det:
            with open(os.path.join(carpeta, "AUDITORIA.txt"), "w", encoding="utf-8") as fh:
                fh.write(det + "\n")
        preparados.append((s, rol, nombre, ok_msg))

    filas = libro_leer()
    ya = {(f["fecha"], f["slug"]) for f in filas}
    for s, rol, nombre, _ in preparados:
        if (fecha, s) not in ya:
            filas.append({"fecha": fecha, "slug": s, "nombre": nombre, "rol": rol,
                          "enviado": None, "radicado": None, "respondio": None})
    libro_escribir(filas)

    print(f"\n{len(preparados)} paquete(s) en {raiz}\n", file=sys.stderr)
    for s, rol, nombre, ok_msg in preparados:
        marca = "" if ok_msg else "  ⚠ auditoría con hallazgos"
        print(f"  [{rol}] {nombre}{marca}", file=sys.stderr)
    if rechazados:
        print("\nNo preparados:", file=sys.stderr)
        for nombre, por in rechazados:
            print(f"  - {nombre}: {por}", file=sys.stderr)
    print("\nNADA SE HA ENVIADO. Los paquetes están listos para que los leas y los mandes tú.",
          file=sys.stderr)
    print("Tablero: python3 -I distribuir.py --tablero", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
