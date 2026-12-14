# Centinela

Detecta indicios de riesgo en la contratación pública colombiana sobre datos abiertos, deja cada
indicio como un expediente que cualquiera puede reproducir, y trae la vía jurídica para convertirlo
en una actuación con plazos reales.

No es un tablero de estadísticas. Es una herramienta para que un ciudadano, una veeduría o un
periodista pase de «esto huele raro» a un escrito radicable, con la norma citada y el término
contado en días hábiles.

```bash
git clone <este-repo> && cd centinela
python3 -I centinela.py --ambito ambitos/tolima.json
```

Sin dependencias: solo Python 3 de la librería estándar. Sin API key: los datos son abiertos.

---

## Lo que lo diferencia de un tablero

**1. Cada indicio trae pegado lo que falta para confirmarlo.** La salida nunca dice «corrupción».
Dice cuál es la hipótesis, qué norma se habría infringido *si se confirma*, cuáles son los falsos
positivos conocidos del detector, qué documento hay que pedir y ante quién. Ese documento es el
objeto de la petición.

**2. Todo es reproducible por un tercero.** Cada expediente guarda la URL exacta de la consulta, el
instante, el número de filas y el **SHA-256 de la respuesta del servidor**. Cualquiera repite la
consulta y obtiene lo mismo, o el dato cambió y queda constancia. El valor probatorio no depende de
quién lo encontró.

**3. Los falsos positivos se publican junto al hallazgo**, no en una nota al pie. Un detector sin
falsos positivos documentados no sirve: ver [CONTRIBUTING.md](CONTRIBUTING.md).

**4. El cruce entre detectores es lo que vale.** Un indicio aislado casi siempre tiene explicación
inocente. Dos detectores independientes sobre el mismo proceso o el mismo proveedor es lo que vale
la pena trabajar. El informe los pone primero.

**5. El truncamiento se declara.** Si un detector devolvió justo el límite de filas, el informe lo
dice: hay más casos de los que se ven.

---

## Los detectores

| ID | Qué busca | Falsos positivos |
| --- | --- | --- |
| C01 | Varios proveedores de una entidad con el mismo representante legal | **Altos.** Las uniones temporales y los consorcios comparten representante por diseño. El detector los separa y solo escala cuando son sociedades distintas |
| C03 | Concentración de contratación en un proveedor | Medios. Hay mercados con un solo proveedor real |
| C04 | Varios contratos de mínima cuantía con el mismo proveedor (posible fraccionamiento) | Medios. El tope de mínima cuantía depende del presupuesto de cada entidad y hay que calcularlo antes de afirmar que se superó |
| C05 | Una sola oferta en modalidad competitiva | Medios-altos. En municipios pequeños es corriente |
| C06 | Plazo de oferta anormalmente corto, medido en **días hábiles** | Medios. La mínima cuantía admite plazos legalmente muy cortos, por eso se excluye |
| C10 | Fecha de inicio anterior a la firma del contrato | Altos como dato: muchos son errores de captura en SECOP. Igual sirve para pedir el expediente |

Diseñados y **no** activos, con lo que falta para activarlos, en `PENDIENTES` de `detectores.py`:
C02 (adición superior al 50 %), C07 (precio fuera de rango por categoría UNSPSC), C08 (proveedor
constituido poco antes de ganar), C09 (contratista sancionado que sigue contratando).
**Son el mejor punto de entrada para contribuir.**

### Por qué este catálogo y no el de OCDS Cardinal

[OCDS Cardinal](https://cardinal.readthedocs.io/) es la herramienta de referencia de Open
Contracting y tiene 11 red flags probados. **Hay que usarlo, no reemplazarlo**: C05 y C06 de aquí
son sus R018 y R003.

Pero Cardinal mide **competencia** —ofertas idénticas, descalificación de la más baja, ganador
tardío— y eso supone que la plata se asigna compitiendo. En Colombia, de unas 1.225 contrataciones
anuales de desarrollo de software, solo unas 58 salen a competencia abierta: el resto es
contratación directa o régimen especial. Un catálogo que solo mire licitaciones deja fuera casi
toda la plata. De ahí C01, C03, C04 y C09, que miran concentración, fraccionamiento, estructura
societaria y reincidencia.

---

## Qué forma tiene un hallazgo

Una corrida departamental típica de una vigencia deja del orden de 200 indicios sobre decenas de
miles de contratos. Los que valen algo no los encuentra ningún detector por separado, sino el
cruce de dos. El patrón que mejor ilustra la idea, con la forma que tiene en el informe:

> **[ENTIDAD] · `[REFERENCIA]` · $8.244.439.703**
> Servicios de vigilancia y seguridad privada con medios tecnológicos. Modalidad: selección
> abreviada subasta inversa.
> Publicado **jueves a las 17:39**. Cierre para recibir ofertas: **martes a las 11:00**. Son
> **3 días hábiles**, y la publicación ocurrió con la jornada del jueves ya terminada.
> **Ofertas recibidas: una (1).**

Ninguno de los dos detectores habría levantado la mano solo. C05 ve una oferta única, que en
subasta inversa es corriente. C06 ve un plazo corto, que por sí mismo puede estar dentro de la
ley. Juntos describen algo distinto: una ventana estrecha que empezó fuera de jornada y a la que
alcanzó a llegar exactamente un proponente.

Cada línea del informe trae la consulta que la produjo, así que cualquiera la repite sobre su
propio departamento y obtiene lo mismo:

```bash
python3 -I socrata.py p6dx-8zbt "id_del_proceso='<ID DEL PROCESO>'"
```

**Esto no es una afirmación de que haya habido una irregularidad.** Ni un plazo corto ni una oferta
única son ilegales; en la subasta inversa la entidad puede adjudicar a un único oferente. Lo que el
cruce de detectores dice es que **esa combinación merece que alguien competente verifique** si el
plazo fue razonable y suficiente para un objeto de esa cuantía. Eso es todo lo que dice, y es
exactamente lo que la herramienta está diseñada para producir.

> **Por qué aquí no se nombra ninguna entidad.** Este repositorio es la herramienta, no el
> expediente. Un caso concreto con nombre, referencia y enlace, escrito en el README por quien
> además va a denunciarlo, es un puntero con fecha hacia el autor — y vuelve atribuible lo que
> debería ser verificable por cualquiera. Los hallazgos se publican por su propio canal
> (`feed.py`) o se radican; el código se queda sin señalar a nadie.

---

## Publicar los hallazgos sin acusar a nadie

`boletin.py` convierte los expedientes en algo difundible. El `informe.md` interno **no se
publica**: trae hipótesis y severidades, o sea valoraciones propias sobre entidades identificadas.
El boletín publica **solo campos del dataset oficial** —lista blanca explícita— con la consulta que
reproduce cada punto al lado, un encabezado que dice expresamente que nada de ahí afirma
irregularidad, y derecho de corrección. Ordenado por lo que todavía se puede evitar: plazo abierto,
luego cerrado sin adjudicar, luego coincidencias de detectores.

```bash
python3 boletin.py --salida salida/tolima-2026 --repo https://github.com/ORG/centinela \
  --titulo "Contratación pública en el Tolima" --destino boletin.md --json boletin.json
python3 revisar-escrito.py boletin.md --publico --repo https://github.com/ORG/centinela
```

Dos reglas que aplica solo: **se publica el patrón, no la magnitud** (un contrato grande con un
solo contrato detrás no es un indicio, es una obra grande), y **un proceso marcado por dos
detectores sale una vez con todos los hechos**, no dos veces con la mitad.

Ver [`plantillas/07-presion-publica-sin-exponerse.md`](plantillas/07-presion-publica-sin-exponerse.md):
lo que provoca represalias no es ser autor de una herramienta, es ser autor de una acusación, y eso
hace que los roles sean separables.

**Alertas de riesgo, no hallazgos.** Un riesgo es la posibilidad de que algo ocurra, no el hecho
de que haya ocurrido — es el mismo marco que la Ley 1474 de 2011 (art. 73) le impone a las
entidades para sus propios mapas de riesgos de corrupción. De ahí salen tres reglas de redacción
del boletín:

- **La etiqueta de cada alerta nombra lo observable, no la conclusión.** El catálogo llama a C04
  «posible fraccionamiento para eludir la modalidad competitiva», que es una hipótesis de trabajo
  correcta para quien ya decidió investigar. Al lado del nombre de una alcaldía, en una página
  abierta, esa frase es una imputación. En público sale como «varios contratos de mínima cuantía
  con el mismo proveedor en poco tiempo». El mapa está en `NOMBRE_PUBLICO`, dentro de
  `boletin.py` porque es la capa de publicación, y **falla cerrado**: un detector sin etiqueta
  traducida sale como «patrón señalado por el barrido automático» y avisa por stderr, nunca con
  su nombre interno.
- **El porqué va en un glosario al final, nunca pegado a un nombre.** La sección «Qué significa
  cada alerta» describe el patrón: por qué preocupa, con qué frecuencia tiene explicación
  legítima y **qué documento la confirma o la descarta**. Describe al patrón, no a la entidad.
  Pegado al nombre deja de ser método y pasa a ser señalamiento.
- **La norma penal o disciplinaria no se publica.** Sirve para decidir dónde se radica una
  denuncia y por eso se queda en el informe de trabajo. Impresa junto a un tipo de alerta, un
  artículo del Código Penal se recorta y se cita al lado del nombre de una entidad. Tampoco salen
  severidades ni códigos de detector.

**Nunca sale el nombre de una persona natural.** Ni en el boletín, ni en el JSON del feed, ni en
el comando que reproduce el punto —donde iría como cédula dentro de `documento_proveedor`—. La
lista blanca `CAMPOS` controla *qué campo* sale, no *de quién*, y el nombre del proveedor viene
del dataset oficial: publicarlo igual pone a un particular bajo sospecha en un documento
difundible. Cuando el contratista es persona natural, el punto sale con su entidad, su valor y su
enlace, y el proveedor dice `persona natural (nombre omitido)`. El sujeto del control es quien
contrató, no quien fue contratado. Un NIT de empresa se reconoce por tener 9 o 10 dígitos
empezando por 8 o 9; lo que no encaje se trata como persona, porque publicar de más no se
deshace.

## Las tres vistas, y por qué no son la misma con más o menos llave

| | Qué trae | Quién la ve |
|---|---|---|
| `informe.md` + `tablero_web.py` | hipótesis, severidades, códigos de detector, nombres y cédulas | solo quien decide qué verificar, con contraseña |
| `boletin.py` | campos del dataset oficial, sin valoraciones, con la consulta que reproduce cada punto | quien sea |
| `tablero_publico.py` | el boletín servido como página web | quien reciba el enlace |

La tentación es quitarle la clave al tablero privado y mandar ese enlace. **No es lo mismo.** El
tablero privado publica valoraciones propias sobre entidades identificadas, que es exactamente la
línea entre señalar un hecho y acusar a alguien. `tablero_publico.py` no decide qué publicar:
`boletin.py` ya lo decidió, y aquí solo se renderiza.

```bash
python3 -I tablero_publico.py --destino /var/www/publico/contratacion
```

Antes de escribir nada hace dos cosas, y si cualquiera falla no publica:

1. Corre `revisar-escrito.py --publico` sobre el boletín. Código 2 (hallazgo grave) aborta.
2. Compara el HTML final contra los expedientes de la corrida y aborta si aparece el nombre o el
   documento de cualquier persona natural. Una página abierta es irrevocable en la práctica: para
   cuando alguien avisa, ya está copiada.

Cuando falla, la página anterior se queda donde está. Es el modo correcto de fallar: vieja y
visible, no nueva y con una fuga. La página dice siempre de qué corrida es, porque una página
abierta que muestra datos viejos sin decirlo es una afirmación falsa frente a terceros.

**Si vigilas el municipio donde vives**, `revisar-escrito.py` va a marcar el nombre del municipio
como fuga de identidad, y tiene razón en general: está en tu `identidad.local.json`. Pero viene
dentro del nombre de las entidades contratantes y no hay forma de quitarlo. Se declara cadena por
cadena con `--permitir-identidad` (o `IDENTIDAD_ESPERADA` en `local.conf`), que solo funciona con
`--publico` y baja esas cadenas concretas a aviso. No silencia la categoría: el nombre, el correo
y el teléfono siguen abortando. Existe porque un auditor que falla siempre se termina saltando
entero, y ahí es cuando deja de atrapar lo que sí importa.

El directorio de la vista pública debe estar **fuera** del de la privada. Si cuelga de la misma
raíz, un error de orden en la config del servidor web expone la privada por la puerta de la
pública.

## Difundir sin convertirse en spam

Se automatiza la difusión, **no el envío**. Son dos cosas distintas y la diferencia decide si el
proyecto se publica o se archiva: un correo idéntico a veinte redacciones no se publica, se
archiva —y cuando veinte medios reciben lo mismo, ninguno lo siente suyo y ninguno lo trabaja—.
Razonamiento completo y reglas en
[`plantillas/08-distribucion.md`](plantillas/08-distribucion.md).

**`feed.py` — el canal del que los demás jalan.** Genera en `docs/` un sitio estático con el
boletín en HTML, Markdown y JSON, más un **feed Atom**. GitHub Pages lo sirve sin configurar nada
y sin costo. Nadie recibe lo que no pidió, no se trata ningún dato personal, y un contralor o un
periodista pueden seguirlo **sin que nadie sepa que lo siguen**.

```bash
python3 feed.py --boletin boletin.md --json boletin.json \
  --dominio https://ORG.github.io/centinela --repo https://github.com/ORG/centinela
```

**`distribuir.py` — prepara un paquete por destinatario y no envía nada.** Tres roles:
`exclusiva` (un solo medio por ciclo, dossier completo, exige citar una nota suya), `aviso` (nota
corta que apunta al canal público, sin adjuntos) y `autoridad` (el escrito que abre término).
Se niega a correr si hay dos `exclusiva`, si el canal no es uno que el destinatario publique, si
un escrito a autoridad no trae dirección de notificaciones, o si el auditor encuentra algo grave.
Lleva el libro de quién recibió qué y avisa cuando la primicia lleva 5 días sin respuesta.

```bash
cp destinatarios.json.ejemplo destinatarios.local.json   # viene sin un solo correo, a propósito
python3 distribuir.py --boletin boletin.md --json boletin.json \
  --destinatarios destinatarios.local.json --feed https://ORG.github.io/centinela
python3 distribuir.py --tablero
```

Y ojo con el auditor, que tiene dos modos porque hay dos destinos: en la vía anónima una URL de
GitHub es una fuga; en la vía pública es obligatoria, porque es lo que vuelve los hallazgos
verificables por cualquiera —y con ello inatribuibles—. `--tolerante` para lo primero,
`--publico --repo <url>` para lo segundo.

## La vía jurídica

La detección es la mitad fácil. `plantillas/` trae la otra:

| Archivo | Cuándo | Plazo |
| --- | --- | --- |
| `01-peticion-acceso-informacion.md` | Siempre primero: un indicio no es prueba, falta el documento | **10 días hábiles** (Ley 1755/2015, art. 14 num. 1) |
| `03-escalada-cuando-no-responden.md` | No respondieron, o negaron alegando reserva | Silencio positivo · tutela · insistencia |
| `02-denuncias-y-a-quien.md` | Ya hay documento: tabla de competencias y escrito base | — |
| `04-via-anonima.md` | Si no quieres exponer tu nombre | Ninguno exigible — ese es su costo |
| `05-no-dejar-rastro.md` | Modelo de amenaza, exposición real y límites de lo alcanzable | — |
| `06-publicar-y-comunidad.md` | Publicar el proyecto, compartimentar correos y cuentas, y por qué una herramienta pública protege más de lo que expone | — |
| `07-presion-publica-sin-exponerse.md` | **Los tres roles separables** y por qué solo uno necesita anonimato; cómo conseguir una cara institucional; disciplina del boletín | — |

Las dos palancas que más rinden y menos se usan, verificadas en el texto de la ley:

- **Silencio positivo** (Ley 1755/2015, art. 14 num. 1). El silencio de la entidad frente a una
  petición de *documentos* no es una negativa que haya que pelear: es una **aceptación**. Pierde el
  derecho de negarlos y tiene 3 días para entregar copias.
- **Carga de la prueba de la reserva** (Ley 1712/2014, art. 29). Es de la entidad. Y el art. 21 la
  obliga a entregar el documento tachando solo la parte reservada: «todo el expediente es
  reservado» no es una respuesta válida.

`seguimiento.py` lleva el reloj de los radicados en **días hábiles**, con los festivos colombianos
calculados por `festivos.py` — Ley Emiliani y móviles de Pascua incluidas, 18 festivos en 2026 — y
dice qué escalada corresponde a cada vencimiento. Contar en días corridos hace reclamar antes de
tiempo o dejar vencer el término para insistir.

---

## Si vas a denunciar

Lee **`plantillas/05-no-dejar-rastro.md`** antes que nada. Resumen honesto: en Colombia **no existe
ley de protección a denunciantes** —el art. 43 de la Ley 1474 de 2011 fue derogado en 2022 y lo que
quedó solo cubre a servidores públicos— y todos los mecanismos de protección que sí existen exigen
estar identificado y ya en riesgo.

Dos herramientas para antes de enviar cualquier cosa:

```bash
cp identidad.local.json.ejemplo identidad.local.json   # una vez, con los datos a proteger
python3 revisar-escrito.py borrador.md    # el texto: ¿delata al autor?
python3 -I anonimizar.py borrador.pdf     # el envase: metadatos
python3 revisar-repo.py .                 # antes de un primer push
```

`anonimizar.py` reconstruye el archivo sin metadatos **y verifica después**. Esa verificación no es
adorno: ghostscript a secas **no borra los metadatos, los migra al paquete XMP**, y sin comprobarlo
el PDF «limpio» sale con el nombre del autor en `dc:creator`. Hacen falta `-dOmitXMP -dOmitInfo
-dOmitID`, probados uno por uno.

---

## Límites que conviene tener claros

- **SECOP tiene huecos.** Los campos de *estado* los actualiza un funcionario, con rezago de días
  o nunca; los de *fecha* los pone el sistema. Por eso los detectores filtran y ordenan por fecha.
  `estado_de_apertura_del_proceso='Abierto'` puede corresponder a un proceso cerrado hace dos
  semanas.
- **El régimen especial casi no se publica.** Las ESE, las universidades públicas y las empresas de
  servicios contratan por regímenes propios con mucho menos detalle. Ahí el camino es la petición
  directa, no el dataset.
- **Lo que no está en SECOP no se detecta:** sobrecostos pactados por fuera, obra mal ejecutada,
  interpuestas personas. Para eso están la petición, la visita y la foto.
- **Esto no sustituye a un abogado.** Las plantillas son buenas plantillas, no asesoría.
- **Un indicio no es una acusación.** Si se usa esta herramienta para señalar personas sin el
  documento que lo sustente, el proyecto habrá hecho más daño que bien.

## Cómo vigilar otra cosa

Copia `ambitos/tolima.json` y cambia el filtro. Un departamento, un municipio, una entidad:

```json
"filtro_ambito": "nit_entidad='800113389'",
"filtro_ambito_procesos": "nit_entidad='800113389'"
```

Los dos filtros existen porque los datasets no usan el mismo nombre de campo: los contratos
(`jbjy-vk9h`) traen `departamento`, los procesos (`p6dx-8zbt`) traen `departamento_entidad`.
Confundirlos devuelve cero resultados sin un solo error.

`excluir_nits` saca entidades del alcance. Úsalo para evitar conflictos de interés: analizar a una
entidad de la que eres contratista contamina el resultado y te desacredita, con razón.

## Archivos

```
centinela.py        motor: corre detectores, cruza, abre expediente, escribe informe
detectores.py       catálogo: hipótesis, norma, falsos positivos, qué pedir, competente
socrata.py          cliente de datos.gov.co con reintentos y congelado de evidencia
festivos.py         días hábiles colombianos (Ley Emiliani + móviles de Pascua)
seguimiento.py      reloj de los radicados y escalada de cada vencimiento
boletin.py          convierte los expedientes en un boletín publicable, sin acusar
feed.py             canal público: sitio estático + Atom + JSON para GitHub Pages
tablero_web.py      vista de trabajo en HTML, sin anonimizar: va con contraseña, no se publica
tablero_publico.py  el boletín servido como página web, para mandar el enlace a quien verifica
distribuir.py       prepara los envíos uno por uno y lleva el libro; no envía nada
anonimizar.py       quita metadatos de PDF/DOCX/JPEG/PNG y verifica el resultado
revisar-escrito.py  audita un borrador: identidad, primera persona, huella de método
revisar-repo.py     audita un repo git antes del primer push
ambitos/            qué vigilar
plantillas/         petición, denuncias, tutela, insistencia, vía anónima, opsec, difusión
docs/               lo que publica feed.py (GitHub Pages sirve esta carpeta)
```

## Contribuir

[CONTRIBUTING.md](CONTRIBUTING.md). El aporte más valioso no es código: es **un detector
calibrado contra el dato real, con sus falsos positivos documentados** — o el reporte de que
corriste un detector, pediste el documento y todo estaba en orden, que es un falso positivo real y
vale tanto como un hallazgo.

Puntos de entrada fáciles: activar **C09** (solo falta cruzar un dataset), o añadir un archivo a
`ambitos/` para tu departamento, que son cinco minutos y una región entera vigilada.

## Licencia

MIT — ver [LICENSE](LICENSE). Úsalo, fórquealo, véndelo si quieres. Solo no lo uses para señalar a
nadie sin el documento en la mano.
