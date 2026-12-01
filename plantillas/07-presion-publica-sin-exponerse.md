# Presión pública con una persona invisible

> «La presión es pública y el anonimato es cuidarme.» Eso no es una contradicción que haya que
> resolver: es la arquitectura correcta, y este documento la hace operable.

---

## El riesgo es real y conviene tenerlo con números

No es una sensación. Registro del Observatorio de **Indepaz**, con corte al **9 de octubre de
2026**:

- **121** líderes, lideresas y defensores de derechos humanos asesinados en 2026.
- **2.012** entre enero de 2016 y esa fecha.
- 97 masacres en 2026; 791 en el acumulado.

A eso se suma lo ya verificado: **Colombia no tiene ley de protección a denunciantes** —el art. 43
de la Ley 1474 de 2011 fue derogado en 2022 y lo que quedó cubre solo a servidores públicos—, y
todos los mecanismos de protección estatales exigen estar identificado y ya en riesgo.

Quien vigila recursos públicos en una región donde hay intereses armados o capturados no está
exagerando al cuidarse. La decisión de ser invisible es una decisión informada, no miedo.

---

## La distinción que lo resuelve todo

**Lo que provoca represalias no es ser autor de una herramienta. Es ser autor de una acusación.**

Nadie amenaza a quien escribe un programa que consulta datos abiertos. Amenazan a quien señala con
el dedo a una persona concreta. Y eso significa que no hay un solo rol que proteger, sino **tres
roles separables**, con riesgos completamente distintos:

| Rol | Qué hace | Riesgo | Quién debe hacerlo |
| --- | --- | --- | --- |
| **1. Autor de la herramienta** | Escribe y mantiene el software | **Prácticamente nulo.** Es un aporte técnico de interés público y, de paso, una carta de presentación profesional | Puede ser público sin problema |
| **2. Publicador de hechos** | Difunde el boletín: datos del dataset oficial más «esto amerita verificación» | **Bajo, si hay disciplina.** Son hechos de la propia entidad, con derecho de corrección y sin imputación | **Una institución o un colectivo**, nunca una persona sola |
| **3. Denunciante de una entidad concreta** | Radica ante Contraloría, Procuraduría o Fiscalía señalando un caso | **Aquí está todo el riesgo** | Anónimo, o un periodista o veeduría que lo asuma |

**Solo el rol 3 necesita anonimato.** Los roles 1 y 2 pueden y deben ser públicos: son la presión.
Mezclarlos es lo que pone a una persona en la mira sin necesidad.

Y hay un efecto de segundo orden que vale oro: **mientras más pública sea la herramienta, más
anónimo queda el rol 3.** Si cualquiera puede clonar el repositorio y producir el mismo hallazgo,
«solo unas pocas personas pudieron haber encontrado esto» deja de ser verdad. La herramienta
pública es, literalmente, un generador de negación plausible para todos sus usuarios.

---

## Por qué el rol 2 debe ser una institución y no un seudónimo

La tentación es publicar con un nombre inventado. Dos razones para no hacerlo:

**Un seudónimo pegado a una huella existente ya está roto.** Si el mismo autor tiene publicado,
con su nombre real, otro proyecto sobre los mismos datasets y la misma región, el seudónimo cae en
una búsqueda. Lo peor que puede pasar no es ser identificado: es creerse protegido sin estarlo.

**Un seudónimo sigue siendo una persona.** La protección no viene de que no sepan cómo te llamas;
viene de que **no haya un individuo al que apuntar**. Un alias concentra el riesgo igual que un
nombre: solo retrasa el momento.

La figura que resuelve esto existe en la ley colombiana y ya está verificada en
[`04-via-anonima.md`](04-via-anonima.md): la **veeduría ciudadana de la Ley 850 de 2003**.

- Se constituye entre varios ciudadanos u organizaciones civiles (arts. 2 y 3), con acta
  inscrita ante la personería municipal o la Cámara de Comercio.
- Su función expresa incluye **vigilar que la contratación se realice conforme a la ley**
  (art. 15 lit. c).
- Puede **elevar derechos de petición y ejercer ante los jueces todas las acciones** que la ley
  consagra (art. 16, modificado por la Ley 1757 de 2015), y obtener información de contratistas,
  interventores y entidades (art. 17).

O sea que la veeduría no solo reparte el riesgo: **recupera el reloj jurídico** —tutela,
insistencia, silencio positivo— que el anonimato puro te quitaba. Es la única figura que da
presión máxima y exposición compartida a la vez.

Tres formas de conseguir una cara institucional, de menos a más esfuerzo:

1. **Entregar el proyecto a una veeduría o organización que ya exista** en tu municipio o
   departamento. Están inscritas en la personería y muchas reciben casos. Tú quedas como
   contribuyente técnico, que es el rol 1.
2. **Entregarlo a un periodista de datos.** La reserva de la fuente es **inviolable** por el art.
   74 de la Constitución, y su medio asume la atribución pública.
3. **Constituir una veeduría propia** con dos o tres personas más. Es el camino más largo y el que
   más control te deja.

La contrapartida honesta: **el acta de la veeduría lleva nombres y documentos y va a un registro
público.** No es anonimato. Es exposición compartida, visible y legalmente armada — y una
represalia contra una veeduría inscrita es mucho más costosa y más escandalosa que contra un
particular.

---

## El mecanismo de presión: el boletín

`boletin.py` es la pieza que faltaba. Convierte los expedientes en algo **publicable**, que es muy
distinto del informe interno.

```bash
python3 boletin.py --salida salida/tolima-2026 \
  --titulo "Contratación pública en el Tolima — noviembre de 2026" \
  --repo https://github.com/ORG/centinela \
  --destino boletin.md

python3 revisar-escrito.py boletin.md --tolerante   # antes de publicar
```

El `informe.md` interno **no se publica nunca**: trae hipótesis, severidades y notas de trabajo, o
sea valoraciones propias sobre entidades identificadas. El boletín publica otra cosa:

- **Solo campos del dataset oficial.** Lista blanca explícita: ninguna severidad, ninguna
  hipótesis, ningún código de detector, ninguna nota interna. Si mañana alguien añade un campo
  interno al expediente, no se filtra por omisión.
- **La consulta que reproduce cada punto, al lado del punto.** El lector no tiene que creerle a
  nadie. Esto es lo que convierte una afirmación en una invitación a comprobar.
- **Un encabezado que dice expresamente** que ninguno de los puntos afirma irregularidad, delito
  ni responsabilidad de nadie, que varias situaciones tienen explicación legítima, y que lo único
  que se afirma es que ameritan verificación.
- **Derecho de corrección explícito:** si la entidad cree que un dato está mal, el dato salió de
  su propio reporte a SECOP y puede corregirlo ahí.
- **Las entidades de `excluir_nits` no aparecen.** Un conflicto de interés desacredita el boletín
  completo, no solo ese punto.
- **Ordenado por lo que todavía se puede evitar**, no por monto: primero los procesos con plazo de
  ofertas corriendo, después los cerrados **sin adjudicar** —mientras no haya adjudicación una
  actuación sigue siendo preventiva—, después las coincidencias de dos detectores, y de último el
  resto.

### La disciplina que lo mantiene seguro

Dos reglas que `boletin.py` aplica solo, y que hay que entender para no romperlas a mano:

**No se publica la magnitud, se publica el patrón.** La primera versión ordenaba por valor y el
boletín salió encabezado por contratos de cien mil millones con **un solo contrato** detrás. Eso no
es un indicio de nada: es una obra grande. Publicarla bajo el título «amerita verificación» es
exactamente el ruido que destruye la credibilidad de un proyecto el primer día, y además es injusto
con la entidad. Ahora solo se publica lo que tiene un patrón concreto: repetición con el mismo
proveedor, varios proveedores con un representante, oferta única, plazo corto o fechas imposibles.

**Un proceso marcado por dos detectores se publica una sola vez, con todos los hechos.** Sin
fusionar, el caso más importante salía dos veces y cada vez con la mitad de los datos: «1 oferta
recibida» en un punto y «3 días hábiles para ofertar» en otro, cuando lo que importa es
precisamente la combinación.

---

## Lo que no se publica nunca, bajo ninguna identidad

- **Una acusación.** Ni en el repositorio, ni en el boletín, ni en redes. «La alcaldía de X se robó
  la plata» consigue una demanda por injuria y calumnia, que la autoridad archive por falta de
  prueba, y cero colaboradores. «Este proceso de $8.244 millones recibió una sola oferta con tres
  días hábiles de plazo; aquí está la consulta» consigue que alguien tenga que explicarse.
- **Los expedientes crudos** de `salida/`, que están en `.gitignore`. Son tu material de trabajo.
- **La celebración de un hallazgo.** Es la forma más común de ligar una denuncia anónima con una
  persona: el entusiasmo con fecha y hora.
- **Cualquier cosa que mencione la relación entre el proyecto y una denuncia concreta.** Esa
  separación es el eje de todo: sin ella, los tres roles se colapsan en uno y vuelve a haber una
  persona a la que apuntar.

---

## Orden de operaciones

1. **Publicar la herramienta.** Con cara institucional si se puede, con la tuya si decides que vale
   la pena, pero publicarla. Es lo que vuelve inatribuibles todos los hallazgos futuros.
2. **Conseguir la cara institucional para el rol 2** antes del primer boletín: una veeduría
   existente, una organización, un periodista, o constituir la veeduría.
3. **Publicar el boletín desde esa cara**, con la disciplina de arriba.
4. **Las denuncias concretas, por su canal**, anónimas o asumidas por la institución, sin
   mencionar nunca el repositorio ni a su autor.
5. **Anotar la Defensoría del Pueblo** (`01-8000-914-814`) desde el primer día. Es la única puerta
   abierta a cualquier denunciante y el lugar donde se radica una presión o una amenaza para que
   quede registro oficial.

## Checklist de cada boletín

- [ ] Generado con `boletin.py`, no escrito a mano.
- [ ] `revisar-escrito.py --tolerante` sin hallazgos graves.
- [ ] Ningún punto con solo magnitud y sin patrón.
- [ ] Ninguna entidad con la que alguien del colectivo tenga relación contractual.
- [ ] El encabezado de no-acusación está intacto.
- [ ] Cada punto tiene su comando de reproducción y su enlace a SECOP.
- [ ] Publicado por la institución o el colectivo, no por una persona.
- [ ] No coincide en el tiempo con ninguna denuncia anónima sobre los mismos procesos.
