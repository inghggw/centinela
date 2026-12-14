#!/usr/bin/env python3
"""Genera un boletín público a partir de los expedientes: presión sin acusación.

  python3 boletin.py --salida salida/tolima-2026
  python3 boletin.py --salida salida/tolima-2026 --solo-cruces --umbral 1000000000

El informe interno (`informe.md`) está escrito para quien va a decidir qué hacer:
trae hipótesis, severidades y notas de trabajo. Eso **no se publica**. Publicarlo
sería difundir una valoración propia sobre entidades identificadas, y ahí empieza
el problema.

Este boletín publica otra cosa: **hechos verificables, con la consulta al lado**, y
una sola afirmación propia, que es la de que merece verificarse. Por eso se puede
difundir con nombre y apellido de las entidades sin acusar a nadie:

  - Solo salen campos que vienen del dataset oficial. Ninguna severidad, ninguna
    hipótesis, ninguna nota interna, ningún código de detector.
  - Cada punto lleva el comando exacto que lo reproduce. El lector no tiene que
    creerle a nadie.
  - El encabezado dice de forma expresa que un indicio no afirma irregularidad.
  - Las entidades de `excluir_nits` no aparecen, porque un conflicto de interés
    desacredita el boletín completo.

El objetivo no es que alguien quede mal: es que un plazo que corre no pase
inadvertido, y que la verificación la pida quien tiene el poder de hacerla.
"""
import argparse
import glob
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from festivos import habiles_entre  # noqa: E402

BOGOTA = timezone(timedelta(hours=-5))

# Campos que sí pueden salir, con su etiqueta. Lista blanca a propósito: si un
# día alguien añade un campo interno al expediente, no se filtra al boletín por
# omisión. Lo contrario —lista negra— falla en silencio.
# Los NIT de empresas y entidades tienen 9 o 10 dígitos y empiezan por 8 o 9. Las
# cédulas de ciudadanía no caen en ese patrón: las viejas tienen 8 dígitos o
# menos, las nuevas 10 empezando por 1.
RE_NIT_EMPRESA = re.compile(r"[89]\d{8,9}")


def es_documento_empresa(doc):
    """True solo si el documento es reconociblemente de una empresa o entidad.

    Falla cerrado: lo que no reconoce se trata como persona natural. Publicar de
    más el nombre de un particular no se deshace; ocultarlo de más cuesta una
    línea de detalle.
    """
    return bool(RE_NIT_EMPRESA.fullmatch(str(doc or "").strip().rstrip(".")))


CAMPOS = [
    ("modalidad_de_contratacion", "Modalidad"),
    ("tipo_de_contrato", "Tipo"),
    ("proveedor_adjudicado", "Proveedor"),
    ("contratos", "Contratos"),
    ("proveedores", "Proveedores distintos"),
    ("respuestas_al_procedimiento", "Ofertas recibidas"),
    ("dias_habiles_para_ofertar", "Días hábiles para ofertar"),
    ("fecha_de_publicacion_del", "Publicado"),
    ("fecha_de_recepcion_de", "Cierre de ofertas"),
    ("fecha_de_firma", "Firma"),
    ("fecha_de_inicio_del_contrato", "Inicio"),
]

ENCABEZADO = """# {titulo}

**{fecha}** · Boletín de seguimiento a la contratación pública

Todos los datos de este boletín provienen del portal oficial de datos abiertos del Estado
colombiano, **datos.gov.co**, de los conjuntos *SECOP II — Procesos de Contratación*
(`p6dx-8zbt`) y *SECOP II — Contratos Electrónicos* (`jbjy-vk9h`). Son de consulta libre, sin
registro y sin clave. Cada punto trae la consulta exacta que lo reproduce.

> **Qué afirma este boletín y qué no.** Cada punto describe **hechos publicados por la propia
> entidad contratante**. Ninguno afirma que exista una irregularidad, un delito ni
> responsabilidad de persona alguna. Las situaciones que se describen pueden tener explicaciones
> legítimas, y varias de ellas la tienen. Lo único que se afirma es que **la combinación de
> hechos descrita amerita verificación por parte de las autoridades competentes**, y se publica
> para que esa verificación pueda ocurrir mientras todavía sirve de algo.
>
> Si una entidad considera que un dato aquí publicado es incorrecto, el dato proviene de su
> propio reporte a SECOP y puede corregirlo allí; la corrección se reflejará en la siguiente
> consulta.

---
"""

CIERRE = """
---

## Cómo verificar cualquier punto de este boletín

Cada punto trae su comando. No hace falta instalar nada más que Python 3:

```bash
git clone {repo} && cd centinela
python3 -I socrata.py p6dx-8zbt "id_del_proceso='EL-ID-QUE-APARECE-ARRIBA'"
```

La herramienta que produjo este boletín es software libre y el método está documentado. Si
encuentras un error, o verificaste un punto y resultó que todo estaba en orden, **repórtalo**:
un falso positivo documentado vale tanto como un hallazgo y mejora la herramienta para todos.

## Qué puede hacer quien lea esto

- **Cualquier persona** puede pedir a la entidad el expediente contractual completo. Es
  información pública y el término es de **10 días hábiles** (Ley 1755 de 2015, art. 14 num. 1).
  Si no responden, la solicitud se entiende aceptada y deben entregar las copias en 3 días.
- **Las contralorías** territoriales y la Contraloría General pueden requerir el expediente y,
  si el proceso no se ha adjudicado, adoptar medidas preventivas.
- **Los concejos municipales y las asambleas** ejercen control político sobre la administración
  (Ley 136 de 1994, art. 38) y pueden citar a los secretarios de despacho a rendir cuentas sobre
  un proceso concreto. **El Congreso** lo ejerce sobre el Gobierno por el artículo 114 de la
  Constitución y puede requerir informes escritos por el artículo 137.
- **Las veedurías ciudadanas** (Ley 850 de 2003) pueden pedir documentos y ejercer acciones
  judiciales. Están inscritas en las personerías municipales.
- **Los periodistas** cuentan con reserva de la fuente, que es inviolable por el artículo 74 de
  la Constitución.
"""


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(d):
    # strftime('%B') depende del locale del sistema y en este servidor devuelve
    # "November" en un boletín en español. Se escribe a mano.
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def pesos(n):
    try:
        return "$" + f"{float(n):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return str(n)


def _dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00").split(".")[0])
    except ValueError:
        return None


def valor(d):
    for k in ("valor_total", "valor_del_contrato", "precio_base"):
        if k in d:
            try:
                return float(d[k])
            except (TypeError, ValueError):
                pass
    return 0.0


def publicable(h):
    """¿Este punto es un indicio, o solo un contrato grande?

    La primera versión ordenaba por valor y el boletín salió encabezado por
    contratos de cien mil millones con `contratos: 1`. Eso no es un indicio de
    nada: es una obra grande, y publicarla bajo el título «amerita verificación»
    es exactamente el ruido que destruye la credibilidad del proyecto. La
    magnitud no es una bandera roja; el patrón sí.

    Se publica solo lo que tiene un patrón concreto detrás.
    """
    d = h["datos"]
    if h.get("nota", "").startswith("CRUCE"):
        return True
    def num(k):
        try:
            return float(d.get(k))
        except (TypeError, ValueError):
            return 0.0
    return any([
        num("contratos") > 1,                         # repetición con el mismo proveedor
        num("proveedores") > 1,                       # varios proveedores, un representante
        num("respuestas_al_procedimiento") == 1,      # oferta única
        d.get("dias_habiles_para_ofertar") is not None,  # plazo corto
        bool(d.get("fecha_de_inicio_del_contrato")) and bool(d.get("fecha_de_firma")),  # fechas
    ])


def preventivo(d):
    """Cerrado pero sin adjudicar: el daño todavía no se consumó."""
    return str(d.get("adjudicado", "")).strip().lower() == "no"


def urgencia(d):
    """Días hábiles que faltan para el cierre, o None si ya pasó o no aplica.

    Es el dato que justifica publicar: un proceso cuyo plazo sigue corriendo
    todavía se puede verificar antes de que el daño se consuma. Un proceso
    cerrado hace un año es historia; este boletín ordena por lo primero.
    """
    cierre = _dt(d.get("fecha_de_recepcion_de"))
    if not cierre:
        return None
    hoy = datetime.now(BOGOTA).date()
    if cierre.date() < hoy:
        return None
    return habiles_entre(hoy, cierre.date())


def cargar(ruta_salida, excluir):
    """Carga los expedientes y **fusiona los que hablan del mismo proceso**.

    Un proceso marcado por dos detectores genera dos expedientes, cada uno con
    los campos que su consulta pidió. Sin fusionarlos el boletín publica el mismo
    proceso dos veces, cada vez con la mitad de los hechos: una entrada dice
    «1 oferta recibida» y pierde «3 días hábiles para ofertar», que es justamente
    el dato que hace que la combinación importe. Separados, los dos indicios
    parecen rutina; juntos, no.
    """
    por_clave = {}
    for p in sorted(glob.glob(os.path.join(ruta_salida, "expedientes", "*.json"))):
        try:
            h = json.load(open(p, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        d = h.get("datos", {})
        if str(d.get("nit_entidad")) in excluir:
            continue

        clave = (d.get("id_del_proceso")
                 or d.get("referencia_del_contrato")
                 or f"{d.get('nit_entidad')}|{d.get('documento_proveedor')}"
                 or h["clave"])
        if clave not in por_clave:
            por_clave[clave] = h
            continue

        otro = por_clave[clave]
        # Los campos se suman; ante conflicto gana el que ya estaba, que es el
        # del detector que llegó primero en orden alfabético y es determinista.
        fusion = dict(d)
        fusion.update(otro["datos"])
        otro["datos"] = fusion
        if h.get("nota", "").startswith("CRUCE") and not otro.get("nota", "").startswith("CRUCE"):
            otro["nota"] = h["nota"]
    return list(por_clave.values())


def reproducir(d):
    """El comando exacto que reproduce el punto, o None si no hay con qué.

    Sin esto el boletín es una afirmación; con esto es una invitación a
    comprobar. Lo usan el boletín en Markdown y el volcado JSON, para que la
    cadena no se escriba dos veces y se desincronice.
    """
    idp = d.get("id_del_proceso")
    nit = d.get("nit_entidad")
    if idp:
        return f"python3 -I socrata.py p6dx-8zbt \"id_del_proceso='{idp}'\""
    if nit and d.get("documento_proveedor"):
        # Si el proveedor es una persona natural, el documento es su cédula, y
        # un comando que la lleva dentro la publica igual que un párrafo. Se
        # pierde precisión y se gana no difundir el documento de identidad de un
        # particular: la consulta queda acotada a la entidad, que es el sujeto
        # del control, y el contrato concreto se ubica por su referencia.
        if not es_documento_empresa(d["documento_proveedor"]):
            return f"python3 -I socrata.py jbjy-vk9h \"nit_entidad='{nit}'\""
        return ("python3 -I socrata.py jbjy-vk9h "
                f"\"nit_entidad='{nit}' AND documento_proveedor='{d['documento_proveedor']}'\"")
    return None


def punto(h, repo):
    d = h["datos"]
    ent = d.get("nombre_entidad") or d.get("entidad") or "entidad no identificada"
    ref = (d.get("referencia_del_proceso") or d.get("referencia_del_contrato")
           or d.get("id_del_proceso") or "")
    L = []
    titulo = f"### {ent}"
    if ref:
        titulo += f" — `{str(ref).strip()}`"
    L.append(titulo)
    L.append("")

    v = valor(d)
    if v:
        etiqueta = "Presupuesto oficial" if "precio_base" in d else "Valor"
        L.append(f"- **{etiqueta}:** {pesos(v)}")
    for clave, etiq in CAMPOS:
        if clave not in d or d[clave] in (None, "", "No Definido", "Sin Descripcion"):
            continue
        val = d[clave]
        # La lista blanca controla *qué campo* sale, no *de quién*. El nombre del
        # proveedor viene del dataset oficial y aun así, cuando el contratista es
        # una persona natural, publicarlo pone a un particular bajo sospecha en
        # un documento difundible. La entidad y el valor sí salen: el sujeto del
        # control es quien contrató, no quien fue contratado.
        if clave == "proveedor_adjudicado" and not es_documento_empresa(
                d.get("documento_proveedor")):
            L.append(f"- **{etiq}:** persona natural (nombre omitido)")
            continue
        if clave.startswith("fecha"):
            dt = _dt(val)
            val = dt.strftime("%d/%m/%Y %H:%M") if dt else val
        L.append(f"- **{etiq}:** {val}")

    falta = urgencia(d)
    if falta is not None:
        aviso = "**el plazo sigue abierto**" if falta > 0 else "**cierra hoy**"
        L.append(f"- ⏳ {aviso} — faltan {falta} día(s) hábil(es) para el cierre de ofertas")

    url = d.get("urlproceso")
    if isinstance(url, dict) and url.get("url"):
        L.append(f"- [Ver el proceso en SECOP]({url['url']})")

    cmd = reproducir(d)
    if cmd:
        L.append(f"- Reproducir: `{cmd}`")
    L.append("")
    return "\n".join(L)


def registro(h):
    """El mismo punto, en estructura, para el canal público y los paquetes.

    Pasa por **la misma lista blanca `CAMPOS`** que el Markdown. Es a propósito:
    el JSON lo van a consumir máquinas ajenas y un feed es irrevocable, así que
    no puede existir una segunda puerta de salida con otras reglas. Si un día se
    añade un campo interno al expediente, aquí tampoco sale. Por lo mismo repite
    el ocultamiento del proveedor persona natural: un feed que ya salió no se
    puede corregir, y es justo el canal donde más caro cuesta.
    """
    d = h["datos"]
    campos = {}
    for clave, etiq in CAMPOS:
        if clave not in d or d[clave] in (None, "", "No Definido", "Sin Descripcion"):
            continue
        if clave == "proveedor_adjudicado" and not es_documento_empresa(
                d.get("documento_proveedor")):
            campos[etiq] = "persona natural (nombre omitido)"
            continue
        campos[etiq] = d[clave]
    url = d.get("urlproceso")
    return {
        "entidad": d.get("nombre_entidad") or d.get("entidad"),
        "nit_entidad": d.get("nit_entidad"),
        "referencia": (d.get("referencia_del_proceso") or d.get("referencia_del_contrato")
                       or d.get("id_del_proceso")),
        "id_del_proceso": d.get("id_del_proceso"),
        "valor": valor(d) or None,
        "campos": campos,
        "dias_habiles_para_el_cierre": urgencia(d),
        "sin_adjudicar": preventivo(d),
        "url_secop": url.get("url") if isinstance(url, dict) else None,
        "reproducir": reproducir(d),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True, help="carpeta salida/<slug>")
    ap.add_argument("--titulo", default="Seguimiento a la contratación pública")
    ap.add_argument("--repo", default="<URL-DEL-REPOSITORIO>")
    ap.add_argument("--umbral", type=float, default=0, help="valor mínimo en pesos")
    ap.add_argument("--max", type=int, default=20, help="máximo de puntos")
    ap.add_argument("--solo-cruces", action="store_true",
                    help="solo donde coincidieron dos detectores")
    ap.add_argument("--destino", help="archivo de salida; por omisión, stdout")
    ap.add_argument("--json", dest="json_destino",
                    help="además, volcar los mismos puntos en JSON (para feed.py y distribuir.py)")
    a = ap.parse_args()

    ambito_nits = set()
    for amb in glob.glob(os.path.join(BASE, "ambitos", "*.json")):
        try:
            ambito_nits |= {str(n) for n in json.load(open(amb, encoding="utf-8")).get("excluir_nits", [])}
        except (OSError, json.JSONDecodeError):
            pass

    exps = cargar(a.salida, ambito_nits)
    if not exps:
        raise SystemExit(f"sin expedientes en {a.salida}")

    if a.solo_cruces:
        exps = [h for h in exps if h.get("nota", "").startswith("CRUCE")]

    exps = [h for h in exps if valor(h["datos"]) >= a.umbral and publicable(h)]

    # Orden por lo que todavía se puede evitar, no por monto:
    #   0. plazo de ofertas abierto
    #   1. cerrado pero sin adjudicar — el daño no se consumó
    #   2. coincidencia de dos detectores
    #   3. el resto, por valor
    # Un boletín ordenado por monto publica historia. Así publica algo que
    # alguien puede usar hoy.
    def orden(h):
        d = h["datos"]
        u = urgencia(d)
        if u is not None:
            return (0, u, 0.0)
        if preventivo(d):
            return (1, 0, -valor(d))
        if h.get("nota", "").startswith("CRUCE"):
            return (2, 0, -valor(d))
        return (3, 0, -valor(d))

    exps.sort(key=orden)
    exps = exps[: a.max]

    partes = [ENCABEZADO.format(titulo=a.titulo, fecha=fecha_larga(datetime.now(BOGOTA)))]

    abiertos = [h for h in exps if urgencia(h["datos"]) is not None]
    sin_adjudicar = [h for h in exps if urgencia(h["datos"]) is None and preventivo(h["datos"])]
    resto = [h for h in exps if h not in abiertos and h not in sin_adjudicar]

    if abiertos:
        partes.append("## Procesos cuyo plazo de ofertas sigue corriendo\n")
        partes.append(
            "Son los que importan hoy: una verificación a tiempo puede evitar el daño en lugar "
            "de documentarlo.\n"
        )
        for h in abiertos:
            partes.append(punto(h, a.repo))

    if sin_adjudicar:
        partes.append("## Procesos cerrados que todavía no se han adjudicado\n")
        partes.append(
            "El plazo para ofertar ya venció, pero **no hay adjudicación**. Mientras no la haya, "
            "una actuación de la autoridad competente sigue siendo preventiva y no solo "
            "resarcitoria.\n"
        )
        for h in sin_adjudicar:
            partes.append(punto(h, a.repo))

    if resto:
        partes.append("## Otros hechos que ameritan verificación\n")
        for h in resto:
            partes.append(punto(h, a.repo))

    partes.append(CIERRE.format(repo=a.repo))
    texto = "\n".join(partes)

    if a.json_destino:
        os.makedirs(os.path.dirname(os.path.abspath(a.json_destino)), exist_ok=True)
        with open(a.json_destino, "w", encoding="utf-8") as fh:
            json.dump({
                "titulo": a.titulo,
                "fecha": datetime.now(BOGOTA).date().isoformat(),
                "fuente": ["datos.gov.co p6dx-8zbt", "datos.gov.co jbjy-vk9h"],
                "advertencia": ("Hechos publicados por la propia entidad contratante. Ningún "
                                "punto afirma irregularidad, delito ni responsabilidad de "
                                "persona alguna."),
                "puntos": [registro(h) for h in exps],
            }, fh, ensure_ascii=False, indent=2)
        print(f"JSON escrito en {a.json_destino}", file=sys.stderr)

    if a.destino:
        with open(a.destino, "w", encoding="utf-8") as fh:
            fh.write(texto)
        print(f"boletín escrito en {a.destino} ({len(exps)} puntos)", file=sys.stderr)
        print("Revísalo antes de publicar:", file=sys.stderr)
        print(f"  python3 revisar-escrito.py {a.destino} --tolerante", file=sys.stderr)
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
