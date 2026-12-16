#!/usr/bin/env python3
"""Catálogo de detectores de riesgo sobre contratación pública colombiana.

Cada detector es una hipótesis falsable, no una acusación. La salida de este
módulo es siempre un INDICIO con tres cosas pegadas:

  1. la consulta exacta que lo produjo (reproducible por cualquiera),
  2. la norma que haría irregular el patrón si se confirma,
  3. el dato que falta para confirmarlo, que es lo que se pide por
     derecho de petición.

Diseño deliberado: los red flags de OCDS Cardinal (open-contracting) miden
competencia — un solo oferente, ofertas idénticas, plazos cortos. Sirven, pero
en Colombia el 92 % de la contratación de servicios no se licita: se adjudica
directa o por régimen especial. Un catálogo que solo mire licitaciones ignora
casi toda la plata. De ahí los detectores C01, C03, C04 y C09, que miran
adjudicación directa, concentración, fraccionamiento y reincidencia.

Datasets usados (datos.gov.co, abiertos, sin API key):
  p6dx-8zbt  SECOP II · Procesos de Contratación   (~9,1 M filas)
  jbjy-vk9h  SECOP II · Contratos Electrónicos     (90 campos)
  cb9c-h8sn  SECOP II · Adiciones
  qmzu-gj57  SECOP II · Proveedores Registrados
  4n4q-k399  Multas y Sanciones SECOP I
"""

# Valores que el dataset usa como "vacío". Si no se excluyen, el detector
# agrupa miles de personas naturales bajo un mismo falso representante legal
# y el primer resultado es siempre basura.
VACIOS = ("Sin Descripcion", "No Definido", "No definido", "NO DEFINIDO")
VACIOS_SQL = "(" + ",".join(f"'{v}'" for v in VACIOS) + ")"

# Modalidades en las que un tercero sí puede presentarse. Lo demás lo escoge
# la entidad, y por eso ahí el indicio relevante no es "ganó uno solo".
COMPETITIVAS = (
    "Licitación pública",
    "Licitación pública Obra Publica",
    "Selección Abreviada de Menor Cuantía",
    "Selección abreviada subasta inversa",
    "Concurso de méritos abierto",
    "Mínima cuantía",
)
COMPETITIVAS_SQL = "(" + ",".join(f"'{m}'" for m in COMPETITIVAS) + ")"


def _f(plantilla: str, ambito: dict) -> str:
    return plantilla.format(**ambito)


DETECTORES = [
    {
        "id": "C01",
        "nombre": "Representante legal compartido por varios proveedores de la misma entidad",
        "severidad": "media",
        "dataset": "jbjy-vk9h",
        "hipotesis": (
            "Una misma persona natural representa a dos o más proveedores distintos que "
            "contratan con la misma entidad. Puede ser el patrón de empresas de fachada "
            "usadas para simular pluralidad de oferentes."
        ),
        "norma": (
            "Si se confirma acuerdo para repartirse o simular competencia: Código Penal "
            "art. 410A (acuerdos restrictivos de la competencia en contratación, adicionado "
            "por Ley 1474 de 2011 art. 27) y Decreto 2153 de 1992 art. 47.1. "
            "Si hay parentesco o sociedad con el ordenador del gasto: inhabilidad de la "
            "Ley 80 de 1993 art. 8."
        ),
        "falsos_positivos": (
            "ALTO. Las uniones temporales y los consorcios designan un representante único, "
            "y un mismo ingeniero puede liderar legítimamente varias UT en el mismo "
            "municipio. Por eso el detector separa las UT/consorcios del resto y solo las "
            "reporta como severidad baja. Lo verdaderamente anómalo es el mismo "
            "representante legal detrás de varias SAS que compiten entre sí."
        ),
        "que_pedir": (
            "Copia de las propuestas de todos los oferentes del proceso, con los "
            "certificados de existencia y representación legal aportados, y el acta de "
            "evaluación. Permite ver si los proveedores con representante común se "
            "presentaron al mismo proceso."
        ),
        "competente": "Superintendencia de Industria y Comercio (colusión) y Fiscalía",
        "consulta": lambda a: dict(
            select=(
                "nombre_entidad,nit_entidad,identificaci_n_representante_legal,"
                "nombre_representante_legal,count(distinct documento_proveedor) AS proveedores,"
                "count(*) AS contratos,sum(valor_del_contrato) AS valor_total"
            ),
            where=_f(
                "{filtro_ambito} AND fecha_de_firma between '{desde}' and '{hasta}' "
                "AND identificaci_n_representante_legal NOT IN " + VACIOS_SQL,
                a,
            ),
            group=(
                "nombre_entidad,nit_entidad,identificaci_n_representante_legal,"
                "nombre_representante_legal"
            ),
            having="count(distinct documento_proveedor) > 1",
            order="valor_total DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C01|{f['nit_entidad']}|{f['identificaci_n_representante_legal']}",
    },
    {
        "id": "C03",
        "nombre": "Concentración de contratación en un solo proveedor",
        "severidad": "media",
        "dataset": "jbjy-vk9h",
        "hipotesis": (
            "Un proveedor concentra una porción desproporcionada del valor contratado por "
            "una entidad en el periodo. No es ilegal, pero es el indicio más común de "
            "captura de una dependencia por un contratista."
        ),
        "norma": (
            "Sin irregularidad por sí misma. Se vuelve relevante si la concentración se "
            "logró eludiendo la selección objetiva (Ley 80 de 1993 art. 29 y Ley 1150 de "
            "2007 art. 5) o por inhabilidad sobreviniente."
        ),
        "falsos_positivos": (
            "MEDIO. Hay mercados donde existe un solo proveedor real (servicios públicos, "
            "licencias de un fabricante, operadores de régimen subsidiado). Siempre hay "
            "que mirar el objeto antes de concluir."
        ),
        "que_pedir": (
            "Estudios previos y análisis del sector de los contratos del proveedor "
            "concentrado, y los estudios de mercado que justificaron no acudir a una "
            "modalidad competitiva."
        ),
        "competente": "Contraloría territorial o Contraloría General (control fiscal)",
        "consulta": lambda a: dict(
            select=(
                "nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor,"
                "count(*) AS contratos,sum(valor_del_contrato) AS valor_total"
            ),
            where=_f(
                "{filtro_ambito} AND fecha_de_firma between '{desde}' and '{hasta}' "
                "AND documento_proveedor NOT IN " + VACIOS_SQL,
                a,
            ),
            group="nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor",
            having=_f("sum(valor_del_contrato) > {umbral_concentracion}", a),
            order="valor_total DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C03|{f['nit_entidad']}|{f['documento_proveedor']}",
    },
    {
        "id": "C04",
        "nombre": "Posible fraccionamiento para eludir la modalidad competitiva",
        "severidad": "alta",
        "dataset": "jbjy-vk9h",
        "hipotesis": (
            "La entidad celebró varios contratos de mínima cuantía con el mismo proveedor "
            "en un periodo corto. Sumados pueden superar el techo de la mínima cuantía, que "
            "es lo que obligaría a una modalidad con publicidad y pluralidad de oferentes."
        ),
        "norma": (
            "Fraccionamiento del objeto para eludir el procedimiento de selección: Ley 80 "
            "de 1993 art. 24 (principio de transparencia) y art. 30; Ley 1474 de 2011. "
            "Puede constituir contrato sin cumplimiento de requisitos legales esenciales, "
            "Código Penal art. 410."
        ),
        "falsos_positivos": (
            "MEDIO. Objetos genuinamente distintos con el mismo proveedor no son "
            "fraccionamiento, y el techo de mínima cuantía depende del presupuesto anual "
            "de cada entidad en SMMLV: hay que calcularlo por entidad antes de afirmar que "
            "se superó. Este detector solo señala el patrón."
        ),
        "que_pedir": (
            "Plan Anual de Adquisiciones de la vigencia, el presupuesto anual de la entidad "
            "(para fijar el techo de menor y mínima cuantía) y los estudios previos de cada "
            "contrato, para establecer si el objeto era divisible."
        ),
        "competente": "Contraloría territorial y Procuraduría (disciplinario)",
        "consulta": lambda a: dict(
            select=(
                "nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor,"
                "count(*) AS contratos,sum(valor_del_contrato) AS valor_total,"
                "min(fecha_de_firma) AS primera,max(fecha_de_firma) AS ultima"
            ),
            where=_f(
                "{filtro_ambito} AND fecha_de_firma between '{desde}' and '{hasta}' "
                "AND modalidad_de_contratacion='Mínima cuantía' "
                "AND documento_proveedor NOT IN " + VACIOS_SQL,
                a,
            ),
            group="nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor",
            having="count(*) > 2",
            order="valor_total DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C04|{f['nit_entidad']}|{f['documento_proveedor']}",
    },
    {
        "id": "C05",
        "nombre": "Un solo oferente en proceso competitivo",
        "severidad": "media",
        "dataset": "p6dx-8zbt",
        "hipotesis": (
            "Un proceso abierto a competencia recibió una única oferta. Equivale al red "
            "flag R018 de OCDS Cardinal. Puede indicar pliegos hechos a la medida de un "
            "proveedor."
        ),
        "norma": (
            "Pliegos direccionados vulneran la selección objetiva (Ley 1150 de 2007 art. 5) "
            "y pueden configurar interés indebido en la celebración de contratos, Código "
            "Penal art. 409."
        ),
        "falsos_positivos": (
            "MEDIO-ALTO. En municipios pequeños y en objetos muy especializados una sola "
            "oferta es corriente. El indicio se vuelve fuerte cuando se repite en la misma "
            "entidad con el mismo ganador."
        ),
        "que_pedir": (
            "Pliego de condiciones definitivo, las observaciones presentadas por "
            "interesados y las respuestas de la entidad. Ahí se ve si alguien reclamó que "
            "los requisitos de experiencia estaban cortados a la medida."
        ),
        "competente": "Contraloría, Procuraduría y Colombia Compra Eficiente",
        "consulta": lambda a: dict(
            select=(
                "entidad,nit_entidad,id_del_proceso,referencia_del_proceso,"
                "modalidad_de_contratacion,nombre_del_procedimiento,precio_base,"
                "respuestas_al_procedimiento,adjudicado,nombre_del_adjudicador,urlproceso"
            ),
            where=_f(
                "{filtro_ambito_procesos} "
                "AND fecha_de_publicacion_del between '{desde}' and '{hasta}' "
                "AND respuestas_al_procedimiento='1' "
                "AND modalidad_de_contratacion IN " + COMPETITIVAS_SQL + " "
                "AND precio_base > {umbral_proceso}",
                a,
            ),
            order="precio_base DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C05|{f.get('id_del_proceso')}",
    },
    {
        "id": "C06",
        "nombre": "Plazo de presentación de ofertas anormalmente corto",
        "severidad": "media",
        "dataset": "p6dx-8zbt",
        "hipotesis": (
            "Entre la publicación del proceso y el cierre para recibir ofertas pasaron "
            "menos días de los razonables para preparar una propuesta. Red flag R003 de "
            "OCDS Cardinal. Reduce de hecho la competencia sin negarla formalmente."
        ),
        "norma": (
            "Vulnera los principios de publicidad y selección objetiva (Ley 80 de 1993 "
            "art. 24 y 29). Los plazos mínimos por modalidad están en el Decreto 1082 de "
            "2015, Libro 2 Parte 2."
        ),
        "falsos_positivos": (
            "MEDIO. La mínima cuantía admite plazos legalmente muy cortos (un día hábil). "
            "El indicio importa sobre todo en licitación pública y menor cuantía, y cuando "
            "el plazo corto coincide con un solo oferente."
        ),
        "que_pedir": (
            "Cronograma del proceso y sus adendas, con la justificación de los plazos y de "
            "cualquier modificación del cierre."
        ),
        "competente": "Contraloría y Procuraduría",
        # El cálculo de días se hace en Python: Socrata no resta fechas de forma
        # portable entre datasets, y aquí los dos campos vienen en husos distintos.
        "consulta": lambda a: dict(
            select=(
                "entidad,nit_entidad,id_del_proceso,referencia_del_proceso,"
                "modalidad_de_contratacion,nombre_del_procedimiento,precio_base,"
                "fecha_de_publicacion_del,fecha_de_recepcion_de,"
                "respuestas_al_procedimiento,urlproceso"
            ),
            where=_f(
                "{filtro_ambito_procesos} "
                "AND fecha_de_publicacion_del between '{desde}' and '{hasta}' "
                "AND modalidad_de_contratacion IN " + COMPETITIVAS_SQL + " "
                "AND modalidad_de_contratacion != 'Mínima cuantía' "
                "AND precio_base > {umbral_proceso} "
                "AND fecha_de_recepcion_de IS NOT NULL",
                a,
            ),
            order="precio_base DESC",
            limit=a.get("limite", 400),
        ),
        "posproceso": "plazo_corto",
        "clave": lambda f: f"C06|{f.get('id_del_proceso')}",
    },
    {
        "id": "C10",
        "nombre": "Fechas imposibles en el contrato",
        "severidad": "alta",
        "dataset": "jbjy-vk9h",
        "hipotesis": (
            "El contrato registra una fecha de inicio anterior a su firma, o una firma "
            "anterior a la adjudicación. Puede ser error de digitación, o puede ser un "
            "contrato legalizado después de haber empezado a ejecutarse."
        ),
        "norma": (
            "Ejecutar antes del perfeccionamiento y del registro presupuestal vulnera el "
            "Estatuto Orgánico de Presupuesto (Decreto 111 de 1996 art. 71) y puede "
            "configurar contrato sin cumplimiento de requisitos legales esenciales, Código "
            "Penal art. 410."
        ),
        "falsos_positivos": (
            "ALTO en términos de dato: buena parte son errores de captura en SECOP. Es un "
            "detector de integridad del dato tanto como de conducta; sirve para pedir el "
            "expediente y comparar con el acta de inicio real."
        ),
        "que_pedir": (
            "Copia del contrato, del acta de inicio, del certificado de disponibilidad "
            "presupuestal y del registro presupuestal, con sus fechas."
        ),
        "competente": "Contraloría territorial",
        "consulta": lambda a: dict(
            select=(
                "nombre_entidad,nit_entidad,referencia_del_contrato,proveedor_adjudicado,"
                "documento_proveedor,modalidad_de_contratacion,valor_del_contrato,"
                "fecha_de_firma,fecha_de_inicio_del_contrato,nombre_ordenador_del_gasto,"
                "objeto_del_contrato,urlproceso"
            ),
            # Sin umbral de valor: un contrato que empieza antes de firmarse es
            # irregular por el hecho, no por el monto. Verificado el 26/11/2026:
            # en Tolima 2026 hay 7 casos sobre 32.067 contratos, y el control
            # invertido (inicio > firma) devuelve 31.185, lo que prueba que
            # Socrata sí compara las dos columnas de fecha.
            where=_f(
                "{filtro_ambito} AND fecha_de_firma between '{desde}' and '{hasta}' "
                "AND fecha_de_inicio_del_contrato < fecha_de_firma",
                a,
            ),
            order="valor_del_contrato DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C10|{f['nit_entidad']}|{f.get('referencia_del_contrato')}",
    },
    {
        "id": "C09",
        "nombre": "Contratista con sanción reciente registrada que vuelve a contratar",
        "severidad": "media",
        "dataset": "jbjy-vk9h",
        "hipotesis": (
            "El contratista aparece en el registro oficial de multas y sanciones de "
            "contratación con una decisión en firme dentro de los últimos años, y vuelve a "
            "contratar con el Estado en el ámbito vigilado. Puede ser normal —una multa no "
            "inhabilita por sí sola— o puede ser una inhabilidad que la entidad no verificó."
        ),
        "norma": (
            "Las inhabilidades para contratar y su término están en la Ley 80 de 1993 art. 8, "
            "con las adiciones de la Ley 1474 de 2011. Cuál aplica depende del tipo de "
            "decisión: la declaratoria de caducidad y las sanciones disciplinarias "
            "inhabilitan; una multa por incumplimiento, por sí sola, no. Verificar antes de "
            "afirmar nada."
        ),
        "falsos_positivos": (
            "ALTO. El cruce se hace por número de documento y el registro no dice si la "
            "decisión genera inhabilidad ni por cuánto tiempo. Una multa pagada no impide "
            "contratar, y el término de las que sí inhabilitan se extingue. Esto señala que "
            "hay algo que mirar en el expediente, no que el contrato sea ilegal."
        ),
        "que_pedir": (
            "La resolución de sanción con constancia de ejecutoria, y del proceso nuevo el "
            "certificado de antecedentes fiscales y disciplinarios que la entidad verificó "
            "antes de adjudicar."
        ),
        "competente": "Contraloría territorial y Procuraduría",
        # Dos consultas: `preparar_c09` en centinela.py averigua primero qué
        # documentos tienen sanción en firme dentro de la ventana, y esta
        # compara contra esa lista. Por eso la plantilla usa una clave que no
        # está en el archivo de ámbito.
        "consulta": lambda a: dict(
            select=(
                "nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor,"
                "count(*) AS contratos,sum(valor_del_contrato) AS valor_total"
            ),
            where=_f(
                "{filtro_ambito} AND fecha_de_firma between '{desde}' and '{hasta}' "
                "AND documento_proveedor in {docs_sancionados_sql}",
                a,
            ),
            group="nombre_entidad,nit_entidad,proveedor_adjudicado,documento_proveedor",
            order="valor_total DESC",
            limit=a.get("limite", 60),
        ),
        "clave": lambda f: f"C09|{f['nit_entidad']}|{f['documento_proveedor']}",
    },
]


# Detectores diseñados pero todavía sin consulta verificada en vivo. No se
# ejecutan: están aquí para que el siguiente que abra el proyecto sepa qué
# falta y no los redescubra. Pasar uno a DETECTORES exige probarlo contra la
# API y anotar sus falsos positivos reales.
#
# C09 salió de aquí el 16/12/2026. Verificación en vivo: 4n4q-k399 responde y
# sigue vigente (firmeza más reciente, 13/12/2026), 176 sanciones en los
# últimos cinco años sobre 118 contratistas distintos. El cruce da 19
# coincidencias a escala nacional y **cero en Tolima 2026**: el criterio
# funciona y en este ámbito no tiene nada que decir, que no es lo mismo que no
# servir.
PENDIENTES = {
    "C02": (
        "Adición superior al 50 % del valor inicial (Ley 80 de 1993 art. 40 parágrafo). "
        "Requiere cruzar jbjy-vk9h con cb9c-h8sn por id_contrato. El dataset de adiciones "
        "trae identificador, id_contrato, tipo, descripcion y fecharegistro, pero el valor "
        "de la adición no aparece en la muestra inspeccionada: hay que confirmar si existe "
        "en otro campo o si toca leer el documento del proceso."
    ),
    "C07": (
        "Precio fuera de rango para la misma categoría UNSPSC. Agrupar por "
        "codigo_de_categoria_principal y tipo_de_contrato, calcular la mediana nacional y "
        "marcar desviaciones. Pendiente resolver que valor_del_contrato no está "
        "normalizado por cantidad: sin unidad de medida, comparar totales mezcla un "
        "computador con mil. Sirve para objetos homogéneos (combustible, pétreos, "
        "licencias)."
    ),
    "C08": (
        "Proveedor constituido poco antes de ganar un contrato grande. Cruzar "
        "documento_proveedor con qmzu-gj57 (Proveedores Registrados) o con RUES para "
        "obtener la fecha de matrícula."
    ),
}
