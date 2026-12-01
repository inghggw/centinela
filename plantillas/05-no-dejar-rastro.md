# No dejar rastro: lo que se puede y lo que no

> Leer antes de enviar nada. Y leer el final, que es la parte incómoda.

---

## Lo que no te puedo prometer

**«Que no nos puedan rastrear por ningún lado» no es alcanzable en absoluto**, y venderte eso
sería el peor servicio posible, porque actuarías con una confianza que no corresponde al riesgo.
Lo que sí es alcanzable, y es mucho, es **poner el costo de atribuirte la denuncia por encima de
lo que tu adversario real está dispuesto a gastar**. Para eso hay que saber quién es.

Tres niveles, y están a distancias enormes entre sí:

**Nivel 1 — el funcionario o contratista molesto.** Mira quién radicó, pregunta en la entidad,
habla con conocidos, revisa quién ha estado pidiendo información. Capacidad técnica: ninguna.
**Contra esto, lo que hay en este documento te vuelve esencialmente inatribuible.**

**Nivel 2 — alguien con plata y contactos locales.** Paga favores dentro de la entidad, consigue
que alguien mire un radicado, cruza quién compite en qué licitación, contrata a un tercero para
que averigüe. Sin poderes legales. **Contra esto, lo de aquí te protege bien, siempre que no te
delates por contenido** — que es por donde se cae casi todo el mundo.

**Nivel 3 — el aparato del Estado con poderes legales.** Fiscalía con orden judicial: datos de
abonado a tu ISP, registros de la empresa de correo, interceptación, allanamiento. Contra esto
ninguna herramienta de este documento es suficiente, y nadie honesto te dirá lo contrario. La
defensa aquí no es técnica, es **jurídica y pública**: no haber cometido ningún delito, y que
tomar represalias contra ti sea costoso y visible.

Conviene nombrar el nivel 3 sin dramatizarlo: para una denuncia ciudadana sobre un proceso de
contratación, sustentada en datos abiertos, activarlo sería desproporcionado y en sí mismo
escandaloso. Pero no es imposible en Colombia, y la decisión de denunciar se toma sabiéndolo.

---

## Dónde está tu exposición real, de mayor a menor

Esto es lo importante de este documento, porque **el canal técnico —la IP, el correo, los
metadatos— es el riesgo más pequeño de la lista, y es el único que la gente atiende.**

### 1. La máquina donde hiciste el análisis. Es la exposición más grande, con diferencia.

Si el servidor o el equipo está contratado a tu nombre, ahí dentro está todo: los expedientes, el
informe que nombra entidades, el historial de comandos, las tareas programadas, los avisos que
salen a tu teléfono. Nada de eso es ilegal —analizar datos públicos es un derecho— pero **la
cadena está completa y escrita**, y si alguna vez alguien mira ahí, la denuncia anónima deja de
ser anónima en treinta segundos. No por un fallo técnico: porque está todo junto.

Qué hacer, en orden de esfuerzo:

- **Que el proyecto no te nombre.** Los identificadores van en `identidad.local.json`, que está en
  `.gitignore`, nunca escritos en el código ni en los ejemplos. Un kit de seguridad que lleva
  dentro el dato que oculta delata a quien protege con solo leerlo. `revisar-repo.py` lo verifica.
- **Redacta el escrito final fuera de ahí**, en un equipo que no esté atado a tu nombre, y no
  guardes el borrador junto al análisis. El análisis puede vivir a la vista: es público y
  legítimo. El acto de denunciar, mejor no.
- **No borres los expedientes.** Son la prueba de que el análisis es anterior, reproducible y de
  buena fe. Borrarlos te deja peor si algún día tienes que explicar algo.
- **Revisa qué notas tuyas narran tu intención de denunciar**, y sepáralas del análisis. Un
  cuaderno que dice «voy a denunciar esto» es una confesión de autoría esperando a ser leída.

### 2. El contenido. Por aquí se cae casi todo el mundo.

Una denuncia que dice «el detector C04 arrojó» o «corrí el script y el hash de la respuesta» no
lleva tu nombre y te identifica igual: en una región hay muy poca gente capaz de escribir eso. La
regla es **citar el dataset por su nombre público y nada más**: «SECOP II — Procesos de
Contratación, `p6dx-8zbt`, datos.gov.co». Cualquiera pudo consultarlo.

Nada de primera persona. Nada de «como contratista del sector». Nada de nombrar herramientas.
Para eso está `revisar-escrito.py`, que busca justamente esto.

### 3. Tu posición en el mercado que analizas.

Si contratas con el Estado o compites en las licitaciones de la región que vigilas, el universo de
autores posibles se reduce a un puñado de personas. Y **saca de tu alcance toda entidad con la que
tengas relación contractual** (`excluir_nits` en el ámbito): no solo por el riesgo, sino porque
denunciar a tu propio contratante es un conflicto de interés que desacredita la denuncia entera.

### 4. El comportamiento y los tiempos.

No envíes la denuncia minutos después de haber entrado a SECOP con tu cuenta. No comentes el tema
con nadie que no sea estrictamente necesario — la guía del Movimiento Ciudadano Anticorrupción
pone esto como punto 2 de las medidas preventivas, antes que cualquier cosa técnica, y tiene
razón: casi todas las filtraciones son conversacionales. No lo publiques en redes. No celebres.

### 5. El canal técnico. El último, no el primero.

- **Tor Browser, no VPN.** Una VPN no te anonimiza: traslada la confianza a una empresa que tiene
  tus datos de pago y responde requerimientos. Tor no tiene a quién cobrarte, y por eso no tiene
  tu identidad. Si usas VPN, que sea *además* de Tor, nunca en su lugar.
- **Correo desechable creado dentro de Tor**, usado solo para esto y nunca para nada más. Ni una
  sola vez desde tu red de casa ni desde tu celular.
- **Jamás inicies sesión en nada tuyo** en la misma sesión del navegador ni en la misma ventana.
- **El celular, fuera.** En Colombia la SIM está registrada a tu nombre: un teléfono es una
  identidad, no un dispositivo.
- **Archivos:** `anonimizar.py`. Recuerda que ghostscript a secas no limpia nada, migra los
  metadatos a XMP; el script ya usa los tres flags correctos, y verifica después.
- **Alternativa de papel, que sigue siendo buenísima:** escrito impreso, sin remitente, radicado
  por correo certificado desde una oficina que no sea la de tu barrio. No tiene IP.

---

## La paradoja de la protección, y conviene verla antes de decidir

Revisé los mecanismos que existen en Colombia, de la guía oficial del Movimiento Ciudadano
Anticorrupción (sept. 2025):

- **Unidad Nacional de Protección** (Decreto 4096 de 2011) — línea `018000 118 228`. Da esquemas
  de seguridad y escolta. **Exige demostrar una relación de liderazgo o representación** que te
  ponga en riesgo: líder social, representante político, periodista, servidor público. Un
  ciudadano que denuncia un contrato **no clasifica**.
- **Fiscalía, Programa de protección a testigos** — línea `01 8000 919 748`. Reubicación, cambio
  de identidad. **Exige ser testigo en un proceso penal** ya abierto y con riesgo inminente. Un
  denunciante anónimo no es testigo de nada.
- **Defensoría del Pueblo** — línea `01-8000-914-814`. Es la única con la puerta abierta a
  «cualquier denunciante que esté sufriendo vulneraciones». Asesora y puede representar por medio
  de defensores públicos. **Esta es tu puerta realista**, y vale tenerla anotada desde ya.

Y lo dice la propia guía, con sus palabras: «**no existe un marco normativo, y medidas o programas
institucionales o no institucionales que protejan de manera específica a las y los denunciantes de
corrupción**».

De ahí la paradoja: **toda la protección disponible exige estar identificado y ya en riesgo.** No
puedes ser anónimo y protegido a la vez. El anonimato no es una forma de protección: es la
decisión de no necesitarla, y funciona solo mientras aguante.

---

## El escudo más fuerte que tienes disponible, y no es técnico

Verificado en el texto de la Constitución:

> **Artículo 73.** «La actividad periodística gozará de protección para garantizar su libertad e
> independencia profesional.»
>
> **Artículo 74.** «[…] **El secreto profesional es inviolable.**»

La reserva de la fuente periodística en Colombia es **constitucional e inviolable**. No es una ley
que mañana puedan derogar, como derogaron en 2022 el artículo 43 de la Ley 1474 que castigaba las
represalias.

Eso significa que **entregarle el expediente a un periodista de datos te da una protección que
ninguna cantidad de Tor te puede dar**:

- Pasas de «denunciante anónimo» —figura sin estatuto, sin reloj, sin protección— a **fuente
  periodística**, amparada por una garantía constitucional.
- El periodista absorbe la atribución: el acto público es suyo, firmado, con su medio detrás.
- Publica, y la publicación presiona mucho más que tres denuncias radicadas. Una entidad puede
  archivar un anónimo en silencio; no puede archivar una portada.
- El periodista pide documentos **con su nombre**, con el reloj de los 10 días hábiles corriendo,
  y recupera toda la vía jurídica que el anonimato te quitaba.

**No hay ninguna instancia de SecureDrop en Colombia ni en América Latina** — lo verifiqué contra
el directorio oficial: las 24 del mundo están en Estados Unidos, Europa, Canadá, Grecia y
Sudáfrica. Así que el primer contacto hay que hacerlo con cuidado: Signal a un número publicado
por el medio, o correo cifrado creado en Tor, nunca el formulario web de contacto.

Candidatos en Colombia que trabajan datos de contratación pública: **Cuestión Pública**, **Consejo de
Redacción** (que forma a periodistas precisamente en datos públicos), **La Liga Contra el
Silencio**, **La Silla Vacía**. Y para casos con riesgo alto, **Forbidden Stories** tiene una red
internacional pensada para que la historia sobreviva aunque le pase algo a la fuente.

---

## Si alguien te contacta

- **No confirmes ni niegues nada.** No hace falta mentir; basta no responder sobre el tema.
- **No borres nada** después de un contacto así. El análisis es legal y la destrucción de material
  se ve peor que el material.
- **Escríbelo todo:** fecha, hora, quién, qué dijo, por qué canal. Es el punto 7 de las medidas
  preventivas de la guía, y es lo que convierte una sensación en una prueba.
- **Llama a la Defensoría del Pueblo** (`01-8000-914-814`) y radica el hecho. Que exista registro
  oficial de que estás siendo presionado cambia por completo tu posición.
- **Rompe el aislamiento.** Cuéntale a alguien de confianza. Una represalia contra alguien cuya
  situación ya conocen tres personas es mucho más costosa.

---

## La parte incómoda: el anonimato perfecto mata el caso

Si nadie puede rastrearte, tampoco nadie puede preguntarte, ampliar, aportar, insistir ni recurrir
el archivo. Y sin alguien empujando, **la mayoría de los expedientes se duermen.** Llevado al
extremo, el anonimato máximo produce impunidad máxima: tú a salvo y el contrato adjudicado igual.

Así que el óptimo **no es el anonimato máximo**, es el mínimo de exposición que todavía permita que
el caso avance. Y la forma de conseguir las dos cosas no es esconderse mejor: es **que el caso
tenga un dueño público que no seas tú.**

Mi recomendación, en orden:

1. **Bájate del navegador lo que ya es público en SECOP II.** Exposición cero, y a veces ya está
   todo ahí.
2. **Denuncia anónima a la contraloría territorial competente**, pidiendo que *ella* requiera el expediente y
   que adopte medidas preventivas antes de la adjudicación. Es gratis, es rápido y no te expone.
   Sirve para abrir y para medir si la entidad muerde.
3. **En paralelo, y es el movimiento que de verdad mueve la aguja: entrégaselo a un periodista de
   datos.** Reserva de fuente constitucional, un dueño público para el caso, y la vía jurídica
   recuperada sin que tú figures.
4. **Si el caso resulta tener fondo y quieres sostenerlo tú, veeduría** (Ley 850 de 2003). Dejas
   de ser una persona sola y recuperas tutela e insistencia, a cambio de figurar en un registro
   público.

La opción 3 es la que yo tomaría. Te deja más protegido que el anonimato puro **y** le da al caso
una posibilidad real de llegar a algo.

---

## Antes de enviar

```bash
cd centinela
cp identidad.local.json.ejemplo identidad.local.json   # una vez, con tus datos

python3 revisar-escrito.py borrador.md    # el texto: ¿te delata?
python3 -I anonimizar.py borrador.pdf     # el envase: metadatos
```

Las dos tienen que salir en `0`. `revisar-escrito.py` busca tu identidad, datos sueltos, primera
persona, huellas de método, lenguaje acusatorio y bloques de firma. Y no confíes en que esté todo:
no entiende lo que dice el texto, solo busca patrones. **Lee el escrito a ojo preguntándote
«¿cuánta gente pudo haber escrito esto?».** Si la respuesta es «pocas», reescríbelo.
