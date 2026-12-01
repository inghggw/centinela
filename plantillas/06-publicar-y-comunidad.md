# Publicar el proyecto y abrirlo a la comunidad

> Esto parece una pregunta de cuentas y correos. En realidad es la decisión estratégica más
> importante del proyecto, y la respuesta no es la que uno espera.

---

## Lo primero: publicar la herramienta te protege más de lo que te expone

Suena al contrario, así que el argumento completo.

**El riesgo número dos de la lista de `05-no-dejar-rastro.md` era la huella de método**: una
denuncia escrita con fluidez de dataset, en una región donde poca gente sabe hacer eso, acota el
universo de autores a un puñado. Eso no se arregla escondiéndose mejor.

**Se arregla publicando la herramienta.** El día que cualquiera pueda clonar un repositorio y
correr el mismo análisis, la frase «solo unas pocas personas podrían haber producido esto» deja de
ser verdad. **Una herramienta pública vuelve inatribuible por construcción cualquier hallazgo que
produzca.** Es la diferencia entre ser el único con un microscopio y vivir en un pueblo donde todos
tienen uno.

Y hay más, que es lo que resuelve la paradoja que quedaba abierta:

- **Publicar una herramienta no es denunciar a nadie.** Es software que consulta datos abiertos.
  Exposición legal: ninguna.
- **La comunidad se vuelve el dueño público que el caso necesitaba.** Un expediente sin nadie que
  empuje se duerme. Veinte personas corriendo el mismo detector en veinte departamentos no se
  duermen, y ninguna carga sola con el costo.
- **Es un activo profesional, no un pasivo.** Mantener la herramienta abierta de análisis de
  contratación pública de un país es una carta de presentación mucho más fuerte que cualquier
  portafolio, incluso —y sobre todo— frente a las entidades.

## La línea que no se cruza

**La herramienta es pública. Las acusaciones no van en la herramienta.**

El repositorio publica el catálogo de detectores, la metodología y un ejemplo con hechos
verificables. Lo que **nunca** va en el repositorio, bajo ninguna identidad, es «miren lo que
encontré en la entidad X» redactado como denuncia. En el momento en que el repositorio afirma que
alguien se robó algo:

- deja de ser una herramienta y se vuelve una imputación pública con nombre y apellido detrás,
- expone a quien la publique a injuria y calumnia,
- y es exactamente lo que provoca represalias.

Los hallazgos concretos viven en `salida/`, que está en `.gitignore` y se queda en tu máquina. Las
denuncias viajan por su canal, anónimas, y **jamás mencionan el repositorio ni a su autor**. Esa
separación es lo que te deja publicar a cara descubierta y denunciar en silencio al mismo tiempo.

---

## Sobre publicar con pseudónimo: lo que cuesta de verdad

Si de todas formas quieres pseudónimo, aquí está el panorama honesto, porque es bastante más duro
de lo que parece y lo peor que puede pasar es creerse protegido sin estarlo.

**Lo que rompe un pseudónimo en git, por orden de frecuencia:**

1. **La configuración por omisión.** Si `user.email` no está definido, git inventa
   `usuario@hostname`. Si eso es un servidor contratado a tu nombre, acabas de publicar el
   identificador de tu factura en un historial inmutable. Esto **ya pasó en dos repositorios
   públicos de este workspace**: la línea de committer dice `root@srv1234567.ejemplo.cloud`. No lo
   filtró una herramienta mal usada: lo filtró el valor por omisión.
2. **Un repositorio anterior sobre el mismo tema.** Si ya tienes publicado, con tu nombre, otro
   proyecto que consulta los mismos datasets y usa los mismos ejemplos de región, el pseudónimo
   está roto antes de empezar. Cualquiera que vea el proyecto nuevo encuentra el viejo en una
   búsqueda.
3. **Reusar una clave SSH o la sesión del CLI.** Una clave ya asociada a tu cuenta real liga las
   dos identidades en el primer push.
4. **Huso horario y jornada.** Todos los commits en un mismo huso dicen dónde vives; el histograma
   de horas dice cuándo trabajas.
5. **El estilo.** Variedad del español, convenciones de nombres, estructura de los comentarios.
   Esto no se puede arreglar con configuración.

**Un push es irreversible en la práctica.** Reescribir el historial no basta: la plataforma
conserva objetos alcanzables y los espejos de terceros copian en minutos.

Antes de cualquier primer push:

```bash
python3 revisar-repo.py .  --esperado "Nombre que SÍ debe aparecer"
```

Revisa identidades de author y committer en todo el historial, correos que nombran la máquina,
uniformidad de huso, archivos rastreados que contienen tu identidad, si falta `user.email`, y
restos que no deberían viajar.

---

## Arquitectura de correos: tres, y nunca se cruzan

El error es tener «un correo seguro». Lo que hace falta es **compartimentar por rol**, porque cada
rol tiene un adversario distinto.

| Rol | Para qué | Cómo se crea | Se cruza con |
| --- | --- | --- | --- |
| **A — Proyecto** | GitHub, redes del proyecto, contacto público, que la gente escriba | Normalmente, desde tu red. No necesita ser anónimo si el proyecto va a cara descubierta | Nunca con C |
| **B — Tips entrantes** | Que alguien te mande información sin exponerse | Proveedor con cifrado, publicado en el repo | Nunca con C |
| **C — Denuncias anónimas** | Enviar una denuncia y nada más | Dentro de Tor, de un solo uso, jamás desde tu red ni tu teléfono | **Con nada** |

**Nunca uses tu correo personal para el rol A.** No por anonimato —el proyecto puede ir con tu
nombre— sino porque un correo público recibe spam, intentos de phishing dirigido y, si el proyecto
molesta a alguien, acoso. Un correo dedicado se puede quemar y reemplazar; el personal no.

**Dato verificado sobre crear el correo C:** Proton documenta que usar Tor Browser hace **más**
probable que te exijan verificación por SMS o por otro correo. O sea: necesitas una identidad para
crear la identidad. Opciones reales, en orden:

1. **Crear la cuenta desde una red que no sea la tuya** (no desde casa, no desde la oficina, no
   desde tu celular) y sin Tor para el registro; después usarla **solo** por Tor. El registro es el
   momento frágil, no el uso.
2. **Un proveedor que no pida teléfono.** Varían con el tiempo; compruébalo el día que lo hagas en
   vez de confiar en una lista de hace un año.
3. **Saltarse el correo.** Un escrito impreso sin remitente, radicado por correo certificado desde
   una oficina que no sea la de tu barrio, no tiene IP, ni proveedor, ni verificación. Sigue siendo
   excelente y casi nadie lo considera.

Y la regla que lo sostiene todo: **jamás abras dos roles en el mismo navegador, la misma sesión o
el mismo dispositivo.** Una sola vez basta.

---

## GitHub, concreto

**Crea una organización, no lo cuelgues de tu cuenta personal.** Es gratis y cambia tres cosas:

- El proyecto tiene identidad propia, no la de una persona. Si mañana entran tres colaboradores, es
  natural; si está bajo tu usuario, siempre será «tu cosa».
- Puedes transferirlo, o entregarlo a una veeduría o a una organización, sin romper los enlaces.
- La atención pública apunta al proyecto, no a ti.

Configuración mínima, en este orden:

```bash
# 1. que el correo nunca viaje en los commits
git config user.name  "Tu nombre o el del proyecto"
git config user.email "ID+usuario@users.noreply.github.com"   # el noreply de tu cuenta

# 2. y en GitHub: Settings → Emails → "Keep my email addresses private"
#    y "Block command line pushes that expose my email"
```

Esa segunda casilla es la que convierte la disciplina en garantía: si algún día olvidas el
`user.email`, el push se rechaza en vez de publicar tu correo.

Lo demás:

- **2FA obligatorio**, con app o llave física, no SMS.
- **Clave SSH nueva y exclusiva** para este proyecto. Nunca reutilices una que ya esté asociada a
  otra cuenta.
- **Ramas protegidas** en `main`, para que una contribución no entre sin revisión.
- **Revisa los Actions antes de aceptar un PR.** Un workflow malicioso en un fork puede leer
  secretos. Para un repo sin secretos el riesgo es bajo, pero si algún día añades uno, cámbialo.
- **Habilita las Issues y pon plantillas.** Es ahí donde la comunidad reporta falsos positivos, que
  es el aporte más valioso del proyecto.

## Redes sociales: lo mínimo que funciona

- **Una cuenta del proyecto, no tuya.** Mismo razonamiento que la organización.
- **Publica método y herramienta, no acusaciones.** «Añadimos un detector de fraccionamiento, así
  se corre» consigue colaboradores. «La alcaldía de X se robó la plata» consigue una demanda y
  cero colaboradores.
- **Dos plataformas bien, mejor que cinco abandonadas.** Para esto, lo que funciona en Colombia es
  donde están periodistas de datos y veedurías; mira dónde conversan ellos antes de abrir cuentas.
- **Nunca desde el mismo navegador que el rol C.**
- **No celebres un hallazgo.** Es la forma más común de ligar una denuncia anónima con una persona:
  el entusiasmo con fecha y hora.

---

## Por qué una comunidad mejora la herramienta de verdad

No es solo más manos. Es que **la calibración de un detector exige falsos positivos reales de
regiones distintas**, y eso una persona sola no lo puede producir.

El catálogo tiene cuatro detectores diseñados y sin activar (`PENDIENTES` en `detectores.py`), y el
primero —contratista sancionado que sigue contratando, con la base legal más limpia de todas— solo
necesita cruzar un dataset. Y `ambitos/` tiene un solo archivo: cada departamento que alguien añada
son cinco minutos de trabajo y una región entera vigilada.

El aporte más valioso, y hay que decirlo en voz alta para que llegue: **«corrí este detector, pedí
el documento, y todo estaba en orden».** Eso es un falso positivo documentado, y vale tanto como un
hallazgo. [CONTRIBUTING.md](../CONTRIBUTING.md) lo pone como norma del proyecto.

---

## Checklist antes de publicar

- [ ] `python3 revisar-repo.py .` sin fugas.
- [ ] `git config user.email` apunta al noreply, y GitHub tiene el correo privado y el bloqueo de
      pushes activados.
- [ ] `.gitignore` cubre `identidad.local.json`, `salida/`, `radicados.json` y las notas
      operativas propias.
- [ ] El README **no acusa a nadie**: hechos verificables y la frase explícita de que un indicio no
      es una afirmación de irregularidad.
- [ ] No hay ningún hallazgo redactado como denuncia dentro del repositorio.
- [ ] Clave SSH nueva, exclusiva, y 2FA activo.
- [ ] El correo del rol A no es tu correo personal.
- [ ] Si vas a denunciar algo además de publicar: el rol C está creado, nunca se abrió en el mismo
      navegador, y la denuncia no menciona el repositorio.
