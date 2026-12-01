# Operar sin poner tu nombre

> Esto reemplaza la plantilla 01 cuando no quieres exponerte. **No es la misma estrategia con el
> nombre tachado: es otra arquitectura**, porque el anonimato cuesta algo concreto y hay que saber
> qué.

---

## Lo primero, porque cambia el plan entero

**La petición de acceso a información NO puede ser anónima.** El artículo 16 numeral 2 de la Ley
1755 de 2015 exige «los nombres y apellidos completos del solicitante […] con indicación de su
documento de identidad y de la dirección donde recibirá correspondencia». Sin eso no hay a dónde
mandar la respuesta y, lo más grave, **no hay legitimación para escalar**: no se puede tutelar lo
que no se puede probar que uno pidió, ni interponer el recurso de insistencia del artículo 26.

Esto es lo que de verdad cuesta el anonimato. Dicho sin rodeos:

| | Con tu nombre | Anónimo |
| --- | --- | --- |
| Pedir documentos a la entidad | Sí, 10 días hábiles | **No** |
| Silencio positivo a tu favor | Sí | No |
| Tutela si no responden | Sí | **No** |
| Recurso de insistencia si alegan reserva | Sí | **No** |
| Denunciar ante Contraloría, Procuraduría, Fiscalía | Sí | **Sí** |
| Que te informen qué pasó con el caso | Sí | No |
| Pedir que no archiven, o recurrir el archivo | Sí | **No** |

El anonimato te quita **el reloj**, que es justamente la herramienta de presión que montamos en
`seguimiento.py`. No te quita la capacidad de denunciar.

## La buena noticia: la denuncia anónima sí funciona, y aquí funciona mejor que de costumbre

Texto literal del artículo 69 del Código de Procedimiento Penal (Ley 906 de 2004):

> «Los escritos anónimos que **no suministren evidencias o datos concretos que permitan encauzar
> la investigación** se archivarán por el fiscal correspondiente.»

Leído al revés, que es como hay que leerlo: **el anónimo que sí aporta datos concretos no se
archiva.** La razón por la que casi todos los anónimos mueren es que son rumor sin soporte.

Lo que produce Centinela es exactamente lo contrario de un rumor: referencia del proceso, NIT de
la entidad, documento del proveedor, valores, fechas, la **URL exacta de la consulta a
datos.gov.co**, el instante en que se hizo y el SHA-256 de la respuesta del servidor. Cualquier
funcionario repite la consulta en treinta segundos y obtiene lo mismo.

**Y esa es la clave de todo: la prueba no depende de quién la manda.** Un testigo anónimo no vale
nada porque nadie puede contrainterrogarlo. Una consulta pública reproducible vale exactamente
igual venga de quien venga. Tu identidad no agrega un gramo de valor probatorio a este caso, así
que renunciar a ella no debilita la denuncia.

## Cómo se resuelve el problema de los documentos sin radicar nada

El truco no es conseguir los documentos tú y entregarlos. Es **hacer que la autoridad los pida**,
que para eso tiene poderes que tú no tienes. La plantilla `02-denuncias-y-a-quien.md` ya trae la
sección «Pruebas que solicito se practiquen», y en la vía anónima esa sección pasa a ser la más
importante del escrito, no un añadido.

Orden de operaciones, de menor a mayor exposición:

**1. Bajar lo que ya es público, desde un navegador. Exposición: cero.**
El área pública de SECOP II publica pliegos, adendas, observaciones, informes de evaluación y
actos de adjudicación de los procesos tramitados por la plataforma. Navegar no deja tu nombre en
ninguna parte: no hay que autenticarse, no hay radicación, no hay trámite. **Empieza siempre por
aquí**, porque muy a menudo el documento que ibas a pedir ya está colgado.

La ficha pública de un proceso se abre con su `noticeUID`:
`https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=<UID>`

> No dejes la URL de **tu** caso escrita en un archivo que vayas a publicar. Un artefacto
> público que apunta al mismo contrato que una denuncia anónima es el «puntero con fecha»
> del que advierte la sección de riesgos, y lo pones tú mismo.

**2. Denuncia anónima pidiendo que la autoridad requiera el expediente. Exposición: baja.**
Es el movimiento central. Plantilla abajo.

**3. Si de verdad hace falta una petición con nombre: que la firme alguien con blindaje.**
No tú. Opciones reales, en orden de facilidad:
- **Una veeduría ciudadana** ya constituida, de las que están inscritas en la personería de tu
  municipio. Buscarlas es gratis y muchas reciben casos.
- **El Centro de Asesoría Legal Anticorrupción (ALAC) de Transparencia por Colombia**, que orienta
  a denunciantes. Advertencia honesta: su propia memoria de 2025 reconoce «un fuerte
  desfinanciamiento por la reducción de la cooperación internacional», así que puede tardar o
  tener la puerta estrecha. Y lo dicen ellos mismos en su guía: **orientan, no protegen.**
- **Un periodista de datos.** Cuestión Pública, La Silla Vacía y Consejo de Redacción trabajan
  este material y tienen canales para recibirlo. Un periodista pide con su nombre, publica, y la
  publicación presiona más que tres denuncias.
- **Un abogado radicando en su propio nombre**, que es lo más limpio si tienes con quién.

## Los riesgos de desanonimización que importan

Lo técnico lo cubre cualquier guía. Esto es lo que de verdad delata:

**1. Tu posición en el mercado que estás analizando.** Si contratas con el Estado, o compites en
las mismas licitaciones que vigilas, el universo de personas capaces de escribir tu denuncia se
reduce a un puñado. No te identifica, pero te pone en una lista corta.

**2. Denunciar a una entidad de la que eres contratista.** Es el error más caro. Te deja como el
sospechoso evidente aunque el escrito sea anónimo, pone en juego tu ingreso, y además es un
conflicto de interés que un investigador usará para desacreditar la denuncia entera, con razón.
Usa `excluir_nits` en el ámbito para sacar de tu alcance toda entidad con la que tengas relación
contractual. Hazlo antes de correr el detector, no cuando tengas el hallazgo delante: ahí se
decide mal.

**3. Una petición con tu nombre seguida de un anónimo sobre el mismo contrato te delata sola.**
Es el peor de los dos mundos: queda un puntero con fecha. Elige una vía y no mezcles.

**4. El estilo del escrito.** No presumas del método. La denuncia va en lenguaje llano y la
consulta va como anexo que cualquiera pudo haber corrido, citando el dataset por su nombre público
(SECOP II — Procesos de Contratación, `p6dx-8zbt`, datos.gov.co). No menciones herramientas, ni
scripts, ni códigos de detector. `revisar-escrito.py` busca exactamente esto.

**5. Los metadatos del archivo.** Un PDF hecho en LibreOffice lleva tu usuario en `/Author`; un
`.docx` lleva autor, empresa y minutos de edición en `docProps`. Usa `anonimizar.py` y **lee lo
que te diga el verificador**: ghostscript a secas no borra los metadatos, los migra a XMP, y el
archivo «limpio» sigue trayendo el nombre.

**6. El canal.** No desde tu correo de siempre ni desde tu red de casa. Ver
[`05-no-dejar-rastro.md`](05-no-dejar-rastro.md).

## Qué pierdes y cómo se compensa

Un anónimo abre el caso pero no lo sostiene: nadie te avisa si lo archivan y no puedes recurrir el
archivo. Es un buen primer movimiento y un mal único movimiento.

La forma estructural de resolverlo no es esconderse mejor: es **no ser una sola persona**. La
veeduría ciudadana de la Ley 850 de 2003 es, literalmente, la figura hecha para esto, y verifiqué
lo que puede hacer:

- **Constituirla** (arts. 2 y 3): varios ciudadanos, o una organización civil, eligen veedores y
  levantan un acta con nombres, documentos, objeto de la vigilancia, nivel territorial y duración.
  Se inscribe ante la **personería municipal** o la **Cámara de Comercio**.
- **Art. 15 lit. c:** su función expresa es «vigilar porque el proceso de contratación se realice
  de acuerdo con los criterios legales».
- **Art. 16** (modificado por el art. 68 de la Ley 1757 de 2015): pueden **elevar derechos de
  petición** y **ejercer ante los jueces todas las acciones** que la ley consagra, intervenir en
  audiencias públicas y denunciar ante las autoridades competentes.
- **Art. 17:** derecho a conocer contratos, presupuestos y cronogramas, y a obtener información de
  supervisores, interventores, contratistas y entidades contratantes.

**La contrapartida, dicha claro: el acta lleva nombres y documentos y va a un registro público.**
Una veeduría no es anonimato, es lo contrario — pero es exposición *compartida* y *armada*:
recupera el reloj, la tutela y la insistencia que el anonimato te quita, y tomar represalias contra
una veeduría inscrita es mucho más visible y más costoso que tomarlas contra un particular.

Y conviene saber esto antes de elegir: **Colombia no tiene todavía ley de protección a
denunciantes.** El artículo 43 de la Ley 1474 de 2011 fue derogado en 2022, y lo que quedó —el
artículo 62 numeral 10 de la Ley 1952 de 2019— sanciona como falta gravísima la represalia contra
«otro **servidor público** que haya denunciado hechos de corrupción». Tú no eres servidor público
de esas entidades, así que esa norma no te cubre. La Ley 2195 de 2022 no llenó el vacío. El
proyecto de ley de protección a denunciantes seguía en trámite en la Cámara a finales de 2025.

Tu instinto no es paranoia: es una lectura correcta de un vacío legal real.

---

## Escrito de denuncia anónima

> Sin encabezado de remitente, sin firma, sin «yo, identificado con…». Y sin una sola afirmación
> que no se pueda comprobar con el anexo.

**DENUNCIA CIUDADANA — PRESUNTAS IRREGULARIDADES EN PROCESO DE CONTRATACIÓN**

Señores
**[CONTRALORÍA DEPARTAMENTAL DEL TOLIMA / PROCURADURÍA REGIONAL / PERSONERÍA MUNICIPAL]**

**Entidad denunciada:** [ENTIDAD] — NIT [NIT]
**Proceso:** [REFERENCIA] — ID [ID DEL PROCESO]
**Valor:** [VALOR]
**Enlace público al proceso:** [URL SECOP]

### 1. Hechos

Todos los hechos que siguen constan en el dataset público **«SECOP II — Procesos de
Contratación»** (`p6dx-8zbt`) del portal de datos abiertos del Estado, `datos.gov.co`, de consulta
libre y sin registro.

1. [HECHO 1, con fecha y cifra.]
2. [HECHO 2.]
3. [HECHO 3.]

### 2. Por qué se solicita la verificación

[Descripción del patrón, en lenguaje llano, redactada como **solicitud de verificación** y no como
afirmación de responsabilidad. Sin adjetivos. Sin atribuir intenciones a nadie.]

No se afirma aquí que exista irregularidad: se solicita que la entidad competente **verifique** si
los hechos descritos, que son públicos y comprobables, se ajustaron a la ley.

### 3. Normas que resultarían infringidas de confirmarse

[Campo `norma` del expediente.]

### 4. Pruebas que se solicita practicar

> **En la vía anónima esta es la sección principal del escrito.** El denunciante no puede pedir
> documentos; la entidad de control sí, y con más fuerza.

1. Requerir a [ENTIDAD] el expediente contractual completo del proceso [REFERENCIA], incluyendo
   estudios previos, análisis del sector, pliego definitivo, adendas, observaciones de interesados
   y sus respuestas, la totalidad de las ofertas recibidas, el informe de evaluación y el acto de
   adjudicación.
2. Requerir el certificado de disponibilidad presupuestal y el registro presupuestal, con fechas.
3. Requerir la justificación del cronograma, en particular del plazo otorgado para presentar
   ofertas, y de las modificaciones que haya tenido.
4. Solicitar a la Cámara de Comercio el certificado histórico de [PROVEEDOR], con fecha de
   matrícula, composición societaria y representantes legales.
5. Cotejar los precios con los de contratos comparables de otras entidades para el mismo objeto.
6. **Si el proceso aún no está adjudicado: adoptar las medidas preventivas que correspondan antes
   de la adjudicación**, pues una vez adjudicado el daño patrimonial se consuma y la actuación
   pasa de preventiva a resarcitoria.

### 5. Anexo

Reporte técnico con la consulta exacta a `datos.gov.co` que sustenta cada hecho, la fecha y hora
de consulta, el número de filas devueltas y el hash SHA-256 de la respuesta del servidor. **La
consulta es reproducible**: basta repetirla para confirmar o descartar lo aquí expuesto, sin
depender de quien remite este escrito.

### 6. Sobre el anonimato de este escrito

Se remite sin identificación del denunciante por temor fundado a represalias, teniendo en cuenta
que el ordenamiento colombiano no contempla aún un régimen general de protección a denunciantes
particulares de hechos de corrupción. Se deja constancia de que, conforme al artículo 69 de la Ley
906 de 2004, este escrito **suministra evidencias y datos concretos que permiten encauzar la
investigación**, y que su contenido es verificable de manera autónoma por la autoridad, sin
necesidad de intervención ni ratificación del denunciante.

---

## Limpiar el archivo antes de enviarlo

```bash
cd centinela
cp identidad.local.json.ejemplo identidad.local.json   # una vez: poner ahí tus datos
python3 -I anonimizar.py denuncia.pdf                  # lee las cadenas de ese archivo
```

Los identificadores van en `identidad.local.json`, que está en `.gitignore`, y **no** escritos
en los ejemplos. Razón: la primera versión de esta plantilla traía el nombre a proteger dentro
del comando, o sea que el kit para no dejar rastro delataba a quien protege con solo leerlo.

Salida `0` = limpio y verificado. Salida `2` = **el archivo todavía te contiene**, normalmente
porque el nombre está en el texto visible y no en las propiedades. No lo envíes hasta que dé `0`.

Maneja PDF (ghostscript con `-dOmitXMP -dOmitInfo -dOmitID`, los tres comprobados uno por uno),
DOCX/XLSX/PPTX (reescribe el zip sin `docProps` y con fechas fijas), JPEG (quita APP1–APP15 y
comentarios: EXIF y GPS incluidos) y PNG (deja solo los chunks de render).

## Checklist antes de enviar

- [ ] Lo público ya se bajó desde el navegador; solo se pide lo que falta.
- [ ] El escrito no contiene «yo», ni cédula, ni correo, ni teléfono, ni firma.
- [ ] No menciona herramientas propias, scripts ni este proyecto.
- [ ] Ninguna afirmación va más allá de lo que prueba el anexo.
- [ ] `anonimizar.py` devolvió `0` para cada archivo adjunto.
- [ ] El canal de envío no es tu correo habitual ni tu red de casa.
- [ ] La entidad denunciada **no** es una con la que contratas.
- [ ] No existe ninguna petición previa a tu nombre sobre el mismo contrato.
