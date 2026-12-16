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
    ("ciudad_entidad", "Municipio"),
    ("departamento_entidad", "Departamento"),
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

**{fecha}** · Barrido automático sobre los datos abiertos del SECOP

Todos los datos provienen del portal oficial de datos abiertos del Estado colombiano,
**datos.gov.co**, donde las propias entidades publican su contratación. Son de consulta libre,
sin registro y sin clave. Cada alerta trae la consulta exacta que la reproduce; el detalle de
qué conjuntos de datos se usan y cómo correr esa consulta está al final, en **Parte técnica**.

> **Qué es una alerta de riesgo y qué no es.** Un riesgo es la **posibilidad** de que algo
> ocurra. No es el hecho de que haya ocurrido. Las entidades públicas colombianas están
> obligadas por la Ley 1474 de 2011 (art. 73) a identificar y administrar sus propios riesgos de
> corrupción: este documento usa esa misma idea desde afuera, sobre los datos que las entidades
> ya publican.
>
> Cada alerta describe **hechos reportados por la propia entidad contratante a SECOP**, y
> señala que esa combinación de hechos coincide con un patrón que, por experiencia, conviene
> revisar. **Ninguna alerta afirma que exista una irregularidad, un delito, un detrimento ni
> responsabilidad de persona alguna.** La mayoría de estos patrones tiene explicación legítima
> y documentada: al final se indica, para cada tipo de alerta, con qué frecuencia esa
> explicación inocente es la correcta y **qué documento concreto la confirma o la descarta**.
>
> Que una entidad aparezca aquí no la señala. Que no aparezca no la respalda: el barrido mira
> patrones en datos, no expedientes.
>
> Si una entidad considera que un dato publicado es incorrecto, el dato proviene de su propio
> reporte a SECOP y puede corregirlo allí; la corrección se reflejará en la siguiente consulta.

---
"""

CIERRE = """
---

## Cómo verificar cualquier alerta

Una alerta sin verificar no sirve para decidir nada, y verificarla es barato. Hay dos caminos y
el segundo es el que de verdad resuelve.

**El dato.** Cada alerta trae la consulta exacta que la reproduce contra el portal oficial, sin
registro y sin clave. Está en la propia alerta y el procedimiento completo, en **Parte
técnica**. Sirve para confirmar que la cifra es la que la entidad publicó, no para explicarla.

**El documento.** Pedir a la entidad el documento que la sección anterior indica para ese tipo
de alerta. Con ese documento la alerta se cierra —en un sentido o en el otro— y deja de ser una
alerta. Es información pública y cualquiera puede pedirla.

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

# Va al final y, en la página web, dentro de un botón plegado. No porque sea secundario —sin
# esto la alerta no se puede comprobar— sino porque un identificador como `p6dx-8zbt` en el
# primer párrafo le dice a un concejal que el documento no es para él. Aquí abajo, el que
# quiera comprobar encuentra todo junto y explicado.
TECNICA = """
## Parte técnica

**De dónde salen los datos.** De `datos.gov.co`, el portal de datos abiertos del Estado
colombiano. Cada conjunto de datos tiene ahí un identificador corto y permanente de ocho
caracteres —el formato de Socrata, la plataforma sobre la que corre el portal— que sirve para
pedirlo por su API sin depender del nombre, que sí cambia con el tiempo. Los dos que usa este
barrido son:

- **`p6dx-8zbt`** — *SECOP II — Procesos de Contratación*: lo que la entidad publica al abrir
  un proceso (presupuesto oficial, modalidad, fechas de publicación y cierre, ofertas
  recibidas).
- **`jbjy-vk9h`** — *SECOP II — Contratos Electrónicos*: los contratos ya firmados (valor,
  proveedor, fechas).

Son de consulta libre, sin registro y sin clave. Abriendo
`https://www.datos.gov.co/resource/p6dx-8zbt.json` en cualquier navegador sale el mismo dato
que ve este barrido.

**Cómo reproducir una alerta.** Cada alerta trae su consulta. Abriendo el detalle técnico de la
alerta aparece una línea como esta, que se copia y se corre con Python 3 y nada más:

```bash
python3 -I socrata.py p6dx-8zbt "id_del_proceso='EL-ID-QUE-APARECE-EN-LA-ALERTA'"
```

Devuelve el registro completo tal como la entidad lo reportó. Si no coincide con lo que dice
la alerta, es un error de esta herramienta y conviene reportarlo.
{repositorio}
"""

# Solo si hay repositorio de verdad. Publicar `git clone <URL-DEL-REPOSITORIO>` en una página
# abierta es peor que no decir nada: delata que el texto se publicó sin leerlo.
REPOSITORIO = """
**El código.** La herramienta que produjo este documento es software libre, con licencia MIT, y
el método está documentado. Cualquiera puede revisarla, correrla sobre su propio municipio o
departamento, y mejorarla: <{repo}>

```bash
git clone {repo} && cd centinela
```

Si encuentras un error, o verificaste una alerta y resultó que todo estaba en orden,
**repórtalo en [las incidencias del repositorio]({repo}/issues)**: una alerta descartada con
documentos vale tanto como una confirmada, y mejora la herramienta para todos.
"""

SIN_REPOSITORIO = """
**El código.** La herramienta que produjo este documento es software libre y el método está
documentado. Si encuentras un error, o verificaste una alerta y resultó que todo estaba en
orden, **repórtalo**: una alerta descartada con documentos vale tanto como una confirmada.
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


# El nombre interno de un detector está escrito para quien ya decidió investigar:
# puede nombrar la conclusión («fraccionamiento para eludir la modalidad
# competitiva») o la intención, porque ahí eso es una hipótesis de trabajo. En
# un documento público, impreso al lado del nombre de una entidad, la misma
# frase es una imputación. La etiqueta pública nombra **lo observable**: el
# patrón que se ve en los datos, sin el porqué. El porqué va en el glosario,
# donde describe al patrón y no a nadie.
#
# Vive aquí y no en detectores.py porque esto es la capa de publicación: el
# catálogo describe lo que se busca, este módulo decide cómo se dice en público.
NOMBRE_PUBLICO = {
    "Representante legal compartido por varios proveedores de la misma entidad":
        "Un mismo representante legal en varios proveedores de la entidad",
    "Concentración de contratación en un solo proveedor":
        "Concentración de contratación en un solo proveedor",
    "Posible fraccionamiento para eludir la modalidad competitiva":
        "Varios contratos de mínima cuantía con el mismo proveedor en poco tiempo",
    "Un solo oferente en proceso competitivo":
        "Un solo oferente en un proceso competitivo",
    "Plazo de presentación de ofertas anormalmente corto":
        "Plazo corto para presentar ofertas",
    "Fechas imposibles en el contrato":
        "Fechas del contrato inconsistentes entre sí",
}

NOMBRE_PUBLICO_GENERICO = "Patrón señalado por el barrido automático"


def nombre_publico(nombre):
    """Etiqueta publicable de un tipo de alerta.

    Falla cerrado como el filtro de personas naturales: un detector nuevo que
    nadie tradujo sale con la etiqueta genérica, no con su nombre interno. Un
    nombre interno que se cuela a una página abierta no se puede despublicar.
    """
    nombre = str(nombre or "").strip()
    if not nombre:
        return NOMBRE_PUBLICO_GENERICO
    if nombre not in NOMBRE_PUBLICO:
        print(f"aviso: el detector «{nombre}» no tiene etiqueta pública en "
              f"NOMBRE_PUBLICO; sale como «{NOMBRE_PUBLICO_GENERICO}»", file=sys.stderr)
        return NOMBRE_PUBLICO_GENERICO
    return NOMBRE_PUBLICO[nombre]


def ficha_riesgo(h):
    """Lo que se puede decir en público *del patrón*, no de quien aparece bajo él.

    Deja fuera tres cosas del expediente a propósito:

    - La **severidad**, que es una valoración propia y en una página abierta se
      lee como calificación de la entidad.
    - El **código del detector**, que es jerga interna y no le dice nada a quien
      va a verificar.
    - La **norma penal o disciplinaria aplicable si se confirma**. Es útil para
      decidir dónde se radica una denuncia y por eso se queda en el informe de
      trabajo. Impresa junto a un tipo de alerta, un artículo del Código Penal
      se recorta y se cita al lado del nombre de una entidad, y ahí la alerta ya
      dejó de ser una alerta.

    Lo que sí sale es lo que permite resolverla: por qué el patrón preocupa, con
    qué frecuencia la explicación es inocente, qué documento la confirma o la
    descarta y quién tiene competencia para pedirlo.
    """
    return {
        "por_que": h.get("hipotesis", ""),
        "falsos_positivos": h.get("falsos_positivos", ""),
        "que_pedir": h.get("que_pedir", ""),
        "competente": h.get("competente", ""),
    }


def glosario(exps):
    """Las fichas de los tipos de riesgo presentes, en orden de aparición."""
    fichas = {}
    for h in exps:
        for nombre in h.get("riesgos", []):
            if nombre not in fichas and nombre in h.get("riesgos_ficha", {}):
                fichas[nombre] = h["riesgos_ficha"][nombre]
    if not fichas:
        return ""

    L = ["## Qué significa cada alerta\n",
         "Esta sección describe **los patrones**, no a las entidades que aparecen arriba. "
         "Para cada tipo de alerta: por qué preocupa, con qué frecuencia resulta tener una "
         "explicación legítima, y **el documento concreto que la confirma o la descarta**. "
         "Ese documento es público y cualquiera puede pedirlo.\n"]
    for nombre, f in fichas.items():
        L.append(f"### {nombre}\n")
        if f.get("por_que"):
            L.append(f"**Por qué es un riesgo.** {f['por_que']}\n")
        if f.get("falsos_positivos"):
            L.append(f"**Con qué frecuencia hay explicación legítima.** {f['falsos_positivos']}\n")
        if f.get("que_pedir"):
            L.append(f"**Qué documento lo resuelve.** {f['que_pedir']}\n")
        if f.get("competente"):
            L.append(f"**Quién puede exigirlo.** {f['competente']}\n")
    return "\n".join(L)


def cargar(ruta_salida, excluir):
    """Carga los expedientes y **fusiona los que hablan del mismo proceso**.

    Un proceso marcado por dos detectores genera dos expedientes, cada uno con
    los campos que su consulta pidió. Sin fusionarlos el boletín publica el mismo
    proceso dos veces, cada vez con la mitad de los hechos: una entrada dice
    «1 oferta recibida» y pierde «3 días hábiles para ofertar», que es justamente
    el dato que hace que la combinación importe. Separados, los dos indicios
    parecen rutina; juntos, no.

    Cada punto se queda además con **los tipos de riesgo que lo señalaron** y su
    ficha: por qué el patrón es un riesgo, con qué frecuencia tiene explicación
    inocente y qué documento lo resuelve. Esa ficha describe el patrón, nunca a
    la entidad, y por eso se publica al final en un glosario y no pegada al
    nombre de nadie: pegada al nombre deja de ser método y pasa a ser señalamiento.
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

        etiqueta = nombre_publico(h.get("nombre"))
        h["riesgos"] = [etiqueta]
        h["riesgos_ficha"] = {etiqueta: ficha_riesgo(h)}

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
        for nombre in h.get("riesgos", []):
            if nombre not in otro["riesgos"]:
                otro["riesgos"].append(nombre)
        otro["riesgos_ficha"].update(h.get("riesgos_ficha", {}))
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

    # El tipo de alerta va al final del punto y nombrado, no en código: dice qué
    # mirar sin calificar a nadie, y manda al glosario, que es donde vive la
    # tasa de falsos positivos y el documento que la resuelve.
    riesgos = h.get("riesgos") or []
    if riesgos:
        etiqueta = "Alerta" if len(riesgos) == 1 else "Alertas que coinciden"
        L.append(f"- **{etiqueta}:** {' + '.join(riesgos)}")
        if len(riesgos) > 1:
            L.append("- Dos patrones distintos coinciden sobre el mismo objeto. No prueba "
                     "nada, pero es lo que conviene revisar primero.")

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
    # Municipio y departamento se repiten arriba, fuera de `campos`, porque la
    # página filtra por ellos y un filtro que lee una etiqueta traducida se
    # rompe el día que alguien cambie la etiqueta. No hay exposición nueva: son
    # los mismos valores que la lista blanca ya publicó ahí abajo.
    return {
        "entidad": d.get("nombre_entidad") or d.get("entidad"),
        "nit_entidad": d.get("nit_entidad"),
        "municipio": campos.get("Municipio"),
        "departamento": campos.get("Departamento"),
        "alertas": list(h.get("riesgos") or []),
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
    ap.add_argument("--titulo",
                    default="Alertas de riesgo en la contratación pública")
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
        partes.append("## Alertas sobre procesos cuyo plazo de ofertas sigue corriendo\n")
        partes.append(
            "Son los que importan hoy: una verificación a tiempo puede evitar el daño en lugar "
            "de documentarlo.\n"
        )
        for h in abiertos:
            partes.append(punto(h, a.repo))

    if sin_adjudicar:
        partes.append("## Alertas sobre procesos cerrados que todavía no se han adjudicado\n")
        partes.append(
            "El plazo para ofertar ya venció, pero **no hay adjudicación**. Mientras no la haya, "
            "una actuación de la autoridad competente sigue siendo preventiva y no solo "
            "resarcitoria.\n"
        )
        for h in sin_adjudicar:
            partes.append(punto(h, a.repo))

    if resto:
        partes.append("## Otras alertas de riesgo\n")
        partes.append(
            "El plazo ya pasó o el contrato ya se firmó. Siguen siendo verificables, y el "
            "control fiscal y disciplinario no se agota porque el proceso haya terminado.\n"
        )
        for h in resto:
            partes.append(punto(h, a.repo))

    glos = glosario(exps)
    if glos:
        partes.append(glos)

    partes.append(CIERRE)
    repo = str(a.repo or "").strip()
    hay_repo = bool(repo) and not repo.startswith("<")
    partes.append(TECNICA.format(
        repositorio=REPOSITORIO.format(repo=repo) if hay_repo else SIN_REPOSITORIO))
    texto = "\n".join(partes)

    if a.json_destino:
        os.makedirs(os.path.dirname(os.path.abspath(a.json_destino)), exist_ok=True)
        with open(a.json_destino, "w", encoding="utf-8") as fh:
            json.dump({
                "titulo": a.titulo,
                "fecha": datetime.now(BOGOTA).date().isoformat(),
                "fuente": ["datos.gov.co p6dx-8zbt", "datos.gov.co jbjy-vk9h"],
                "advertencia": ("Hechos publicados por la propia entidad contratante. Ningún "
                                "punto afirma irregularidad, delito, detrimento ni "
                                "responsabilidad de persona alguna. Cada punto es una alerta "
                                "de riesgo: la posibilidad de que algo ocurra, no el hecho de "
                                "que haya ocurrido."),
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
