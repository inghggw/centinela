# 08 · Automatizar la difusión sin convertirse en spam

La pregunta era si se puede automatizar el envío de reportes a veedurías y medios. La respuesta
corta: **sí a automatizar la difusión, no a automatizar el envío.** Son dos cosas distintas y
la diferencia decide si el proyecto se publica o se archiva.

---

## 1. Por qué un correo masivo a las redacciones no funciona

No es una objeción de estilo. Son cuatro problemas concretos, en orden de gravedad.

**El envío idéntico a veinte redacciones no se publica: se archiva.** Una redacción recibe
decenas de boletines de prensa al día y los descarta por oficio; lo que mueve a un periodista de
datos es un mensaje que demuestra que leyó lo que él publica. Y hay un efecto peor que el
descarte: cuando veinte medios reciben lo mismo, **ninguno lo siente suyo y ninguno lo trabaja**,
mientras uno solo con primicia sí lo saca. Difundir a todos a la vez es la forma más confiable de
que nadie publique.

**Las direcciones de los periodistas son datos personales.** La Ley 1581 de 2012 somete su
tratamiento a autorización previa del titular. Recolectar correos de personas naturales de sus
perfiles o de sus firmas de artículo para meterlos en una lista de envío automático es
tratamiento sin autorización, y le regala a cualquiera un motivo legítimo para atacar al
proyecto en vez de a los hechos. De ahí la regla que el script hace cumplir: solo **canales
institucionales que el propio medio publicó para recibir información** (`prensa@`,
`denuncias@`), **canales oficiales de entidades**, y quien **se suscribió**.

**Un envío automático y repetido mata la cuenta que más hay que cuidar.** Todo proveedor de
correo trata el envío masivo desde una cuenta nueva como abuso: la cuenta cae y con ella la
identidad del proyecto. Además cada mensaje viaja con la IP del servidor, el hostname y una
regularidad horaria de máquina — la misma clase de huella que ya se filtró una vez en el
committer de git.

**Automatizar el disparo es automatizar el error.** Este proyecto ya produjo un falso positivo
real: un representante que aparecía en varias ofertas y resultaba ser un patrón legítimo de
uniones temporales. Un humano que lee antes de enviar lo caza. Una tubería que envía sola, no —
y un correo enviado no se puede retirar.

---

## 2. Lo que sí se automatiza, y es casi todo

### a) El canal de jalar: `feed.py`

La difusión masiva sin riesgo existe, pero funciona al revés: **la herramienta publica y el
destinatario decide venir.** `feed.py` genera un sitio estático en `docs/` con el boletín en
HTML, en Markdown y en JSON, más un **feed Atom**. GitHub Pages lo sirve sin configurar nada
(Settings → Pages → Source: `main` / `/docs`) y sin costo.

Nadie recibe nada que no pidió, no se trata ningún dato personal de nadie, no hay cuenta de
correo que un proveedor pueda cerrar, y un boletín publicado tiene fecha verificable por terceros
(el commit; y si se le pasa a `archive.org`, también el archivo web).

El Atom es la pieza que trabaja callada. Una redacción de datos no se suscribe a un remitente
desconocido, pero sí mete una URL de Atom en su lector. Y una veeduría, un concejal o un
contralor pueden seguirlo **sin que nadie sepa que lo siguen** — eso último importa en el Tolima.
Invierte la carga: en vez de perseguir a veinte medios cada semana, el que ya está interesado se
queda enterado solo.

Si algún día hace falta una lista de suscriptores de verdad, se monta con **listmonk** (software
libre, autoalojado, con doble confirmación y baja automática), no con un remitente propio.

### b) El empaquetado y la disciplina: `distribuir.py`

Prepara un paquete por destinatario y **no envía nada**. Lo que automatiza es lo mecánico y lo
que se olvida: el texto base distinto según el tipo de destinatario, la auditoría de cada mensaje
antes de que salga, el libro de quién recibió qué y cuándo, y el reloj de a quién hay que
insistirle. Queda un solo gesto humano, el único que de verdad requiere criterio: leer y pulsar
enviar.

Tres roles, y son tres por una razón:

| Rol | Quién | Qué recibe |
|---|---|---|
| `exclusiva` | **un solo** medio por ciclo | dossier completo y mensaje personalizado; exige el campo `cobertura` |
| `aviso` | los demás medios | nota corta que apunta al canal público, **sin adjuntos** |
| `autoridad` | contralorías, personerías, veedurías | el escrito que abre término legal |

Reglas que el script **impide saltarse**, no recomienda:

- **Dos `exclusiva` a la vez: se niega a correr.** Una primicia ofrecida a dos medios no es una
  primicia, y el que se entera deja de confiar en la fuente para siempre.
- **`exclusiva` sin `cobertura`: no prepara el paquete.** Ese campo es una nota concreta del medio
  y por qué este caso se le parece; el mensaje lo cita. Sin eso es un boletín de prensa.
- **Base de contacto ilegítima: no prepara el paquete.** Solo `canal_publicado`,
  `directorio_oficial` u `opt_in`. Lo demás queda en la lista de «contacto manual».
- **Tope de avisos por ciclo** (8 por omisión). Más que eso ya es un envío masivo con otro nombre.
- **`autoridad` sin dirección de notificaciones: no prepara el paquete.** Un escrito sin dónde
  notificar no abre término: no corren los 10 días hábiles ni opera el silencio positivo del
  art. 14.1 de la Ley 1755 de 2015. Es el dato que convierte el escrito en reloj.
- **Hallazgo grave del auditor en el boletín: no prepara nada.**

### c) Las dos auditorías, que no son la misma

Esto salió al construir el canal público y vale anotarlo porque es contraintuitivo:
`revisar-escrito.py` estaba escrito para la **vía anónima**, donde mencionar el método o una URL
de GitHub es una fuga. En la **vía pública** el método se publica a propósito —es lo que vuelve
los hallazgos verificables por cualquiera y, con ello, inatribuibles— y la URL del repositorio es
obligatoria. El mismo archivo pasado por el mismo auditor da resultados opuestos según a dónde
vaya, y eso no es un error: son dos destinos con dos reglas.

```bash
python3 -I revisar-escrito.py escrito.md --tolerante                    # vía anónima
python3 -I revisar-escrito.py boletin.md --publico --repo https://github.com/ORG/centinela
```

`--publico` omite la revisión de método y acepta las URL del proyecto declaradas con `--repo`
(prefijo exacto: si mañana se cuela `github.com/su-usuario-real`, salta igual). Identidad, datos
sueltos, primera persona y acusación se siguen revisando: que el proyecto sea público no autoriza
a imputarle un delito a nadie. Y `--permitir` declara el dato de contacto que el documento debe
llevar por ley, para que el auditor no marque como fuga la dirección de notificaciones.

---

## 3. El ciclo completo

```bash
# 1. escanear y armar expedientes (esto sí puede ir en cron)
./cron-escaneo.sh

# 2. boletín en Markdown y en JSON, con la misma lista blanca
python3 -I boletin.py --salida salida/tolima-2026 \
  --titulo "Contratación pública en el Tolima" \
  --repo https://github.com/ORG/centinela \
  --destino salida/boletin.md --json salida/boletin.json

# 3. canal público: sitio + Atom + JSON
python3 -I feed.py --boletin salida/boletin.md --json salida/boletin.json \
  --dominio https://ORG.github.io/centinela --repo https://github.com/ORG/centinela
git add docs && git commit -m "boletín $(date +%F)" && git push

# 4. paquetes por destinatario (NO envía)
python3 -I distribuir.py --boletin salida/boletin.md --json salida/boletin.json \
  --destinatarios destinatarios.local.json \
  --feed https://ORG.github.io/centinela --repo https://github.com/ORG/centinela

# 5. leer cada mensaje.txt, enviarlo a mano, y anotarlo
python3 -I distribuir.py --marcar-enviado cuestion-publica --fecha $(date +%F)
python3 -I distribuir.py --tablero
```

**Qué puede ir en cron y qué no.** Pueden: el escaneo, el boletín y la preparación de paquetes —
producen archivos, y un archivo mal hecho no sale de la máquina. No pueden: el envío, nunca; y el
`git push` del canal público, no todavía. Publicar automáticamente solo tiene sentido cuando el
detector acumule historia de boletines sin hallazgos graves; hasta entonces el `push` lo hace una
persona que leyó el boletín. Lo que entra a un feed ya está en los lectores de los suscriptores
aunque después se borre del repositorio.

---

## 4. La disciplina de cada ciclo

**La primicia tiene reloj.** Si el medio con `exclusiva` no responde en **5 días hábiles**, se
libera: pasa a `aviso` y el caso queda disponible para otro. El tablero lo avisa solo. Un medio
que se sienta dueño indefinido de un hallazgo con un plazo corriendo es un medio que lo mata.

**El aviso no compite con la primicia.** Por eso no lleva adjuntos: solo dice que el canal existe
y que el boletín de hoy tiene tantos puntos. Quien quiera el fondo lo pide, y ahí sí hay
conversación individual.

**El escrito a autoridad no es prensa.** No busca difusión: busca término. Va con solicitud
concreta, dirección de notificaciones y anotación en `seguimiento.py`. El reloj jurídico es la
única presión que no depende de que a alguien le parezca interesante.

**Un ciclo sin nada urgente no se envía.** Si ningún proceso tiene plazo abierto ni está cerrado
sin adjudicar, el boletín se publica en el canal y no se le escribe a nadie. La credibilidad se
gasta rápido avisando de lo que no es urgente, y se necesita entera el día que lo sea.

**El falso positivo se publica igual.** «Verifiqué este punto, pedí el expediente y todo estaba
en orden» es el aporte más valioso que puede recibir el proyecto, y publicarlo es lo que lo
distingue de una campaña.

---

## 5. Lo que falta y no lo resuelve ningún script

`destinatarios.json.ejemplo` viene **sin una sola dirección de correo**, a propósito. Hay que
verificar en la web de cada medio y de cada entidad el canal que ellos publican hoy, y cambiar
`base` de `por_verificar` a la base real. Una dirección inventada o vieja hace que el proyecto se
presente con un rebote.

Y sigue pendiente la decisión que importa más que toda esta tubería: **quién firma.** Ver
[07-presion-publica-sin-exponerse.md](07-presion-publica-sin-exponerse.md). Una veeduría ya
inscrita en la personería de tu municipio puede recibir todo esto y enviarlo con su nombre; entonces
deja de haber un individuo al que apuntar, y vuelve el reloj jurídico que el anonimato quita.
Mientras el campo `firma` diga `[PENDIENTE]`, los paquetes se preparan pero no deberían salir.
