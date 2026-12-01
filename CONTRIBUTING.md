# Cómo contribuir

El aporte más valioso no es código: es **un detector calibrado contra el dato real, con sus falsos
positivos documentados.** Un detector que nadie probó contra la fuente miente con seguridad, y en
este proyecto un detector que miente no es un bug: es alguien señalado sin razón.

Puedes contribuir sin saber programar. Ver «Otras formas» al final.

## La regla que sostiene el proyecto

**Ningún detector entra sin falsos positivos documentados.** No es burocracia, es la lección que
casi hundió el primer detector del catálogo.

C01 busca proveedores distintos de la misma entidad que comparten representante legal. En su primera
corrida puso de primero a una persona con **$54.242 millones** en cuatro uniones temporales entre
dos entidades. Parecía el hallazgo del año. **Es un patrón perfectamente legítimo**: una unión
temporal designa un representante único, y un mismo ingeniero puede liderar varias en la misma
región sin que nada esté mal.

Si eso se hubiera publicado, el proyecto habría acusado a un inocente en su primer día.

La corrección fue consultar los proveedores de cada hallazgo, separar las UT y los consorcios del
resto, y degradar a severidad baja los que solo son UT. Al aplicarlo, el caso de $54.242 millones se
hundió y quedó arriba uno de $30 millones —dos sociedades, sin UT, mismo representante— que es el
patrón que de verdad importa.

De ahí las tres reglas:

1. **Corre el detector contra datos reales antes de proponerlo.** Al menos un departamento y un año
   completo. Pega la salida en el PR.
2. **Mira los diez primeros resultados uno por uno** y explica por qué cada uno es o no es un
   indicio. Ahí se descubren los falsos positivos, no pensando.
3. **Escribe el campo `falsos_positivos` con lo que encontraste**, no con lo que imaginas. Si dice
   «bajos» y no probaste, es mentira.

## Añadir un detector

Cada entrada de `DETECTORES` en `detectores.py` es un diccionario con estos campos. Ninguno es
opcional:

```python
{
    "id": "C11",
    "nombre": "frase corta que se lee en el informe",
    "severidad": "alta | media | baja",
    "dataset": "jbjy-vk9h",
    "hipotesis": "Qué patrón busca y por qué podría indicar algo. Sin adjetivos.",
    "norma": "Qué norma se habría infringido SI SE CONFIRMA. Artículo y ley exactos.",
    "falsos_positivos": "ALTO/MEDIO/BAJO y por qué, con los casos reales que encontraste.",
    "que_pedir": "El documento concreto que falta para confirmarlo.",
    "competente": "Quién investiga esto: Contraloría, Procuraduría, SIC, Fiscalía…",
    "consulta": lambda a: dict(select=..., where=..., group=..., limit=...),
    "clave": lambda f: f"C11|{f['nit_entidad']}|{f['algo']}",
}
```

Notas que ahorran horas:

- **`clave` tiene que ser estable entre corridas.** Es lo que permite avisar solo de lo nuevo. Si
  incluye un valor que cambia (un total, una fecha de consulta), el detector grita lo mismo cada
  día y se deja de leer.
- **Excluye los vacíos del dataset.** `Sin Descripcion` y `No Definido` son valores reales en
  SECOP. Sin excluirlos, agrupar por representante legal junta miles de personas naturales bajo un
  mismo falso representante y el primer resultado es siempre basura. Usa `VACIOS_SQL`.
- **Filtra por fecha, nunca por estado.** Los campos de estado los actualiza un funcionario con
  rezago de días o nunca; los de fecha los pone el sistema. `estado_de_apertura_del_proceso =
  'Abierto'` aparece en procesos cerrados hace semanas. El campo que de verdad dice si un plazo
  sigue corriendo es `fecha_de_recepcion_de`.
- **Si necesitas restar fechas, hazlo en Python.** Dentro de una misma fila del mismo dataset hay
  campos en hora local y campos en UTC, con cinco horas de diferencia. Y si el resultado es un
  plazo legal, cuéntalo en **días hábiles** con `festivos.py`: un plazo de «4,72 días corridos» son
  3 hábiles, y lo que cuenta ante una autoridad son los hábiles.
- **Valida el predicado, no solo cuentes resultados.** Si tu detector devuelve 0, corre la consulta
  de control invertida antes de concluir que no hay casos. C10 parecía roto porque devolvía 0; el
  control invertido dio 31.185 contra 7, y el detector estaba bien: lo que sobraba era un umbral.
- **Declara el truncamiento.** Si la consulta devuelve justo el límite, hay más casos de los que se
  ven y el informe tiene que decirlo.

## Detectores que faltan, en orden de utilidad

Están descritos en `PENDIENTES` de `detectores.py` con lo que falta para cada uno:

- **C09 — contratista sancionado que sigue contratando.** El de base legal más limpia de todos:
  inhabilidad del art. 8 de la Ley 80 de 1993. Solo falta cruzar `documento_proveedor` con el
  dataset `4n4q-k399` (Multas y Sanciones). **Empieza por aquí.**
- **C02 — adición superior al 50 % del valor inicial.** Regla de bordes nítidos (Ley 80, art. 40
  parágrafo). El obstáculo: el valor de la adición no aparece en el dataset de adiciones
  (`cb9c-h8sn`) donde debería. Resolver dónde vive ese dato es un aporte grande por sí solo.
- **C07 — precio fuera de rango por categoría UNSPSC.** El reto no es la mediana, es que
  `valor_del_contrato` no está normalizado por cantidad: sin unidad de medida, comparar totales
  mezcla un computador con mil. Sirve para objetos homogéneos.
- **C08 — proveedor constituido poco antes de ganar un contrato grande.** Cruzar con
  `qmzu-gj57` o con el RUES para obtener la fecha de matrícula.

## Otras formas de contribuir, igual de valiosas

- **Un ámbito nuevo.** `ambitos/` solo tiene el Tolima. Un archivo por departamento o por municipio
  es un aporte de cinco minutos que vuelve la herramienta útil para otra región.
- **Verificar un indicio y contar qué pasó.** Si corriste un detector, pediste el documento y
  resultó que todo estaba en orden, **eso es información valiosísima**: es un falso positivo real
  documentado. Ábrelo como issue. Vale tanto como un hallazgo.
- **Traducir las plantillas a lenguaje más llano.** Están escritas para que las entienda alguien sin
  abogado, y seguro se puede mejorar.
- **Corregir derecho.** Si una norma citada está derogada o mal interpretada, es el bug más grave
  que puede tener el proyecto. Las normas cambian: el art. 43 de la Ley 1474 de 2011 fue derogado en
  2022 y mucha documentación por ahí sigue citándolo como vigente.
- **Reportar un campo del dataset que miente.** La mitad del valor de este proyecto está en saber
  qué campo de SECOP se puede creer y cuál no.

## Lo que no va a entrar

- **Detectores que señalan personas naturales por su nombre** sin un patrón estructural detrás.
- **Lenguaje acusatorio en la salida.** Las plantillas y los informes dicen «indicio» y «solicito
  que se verifique». Si un PR cambia eso por «evidencia de corrupción», se rechaza: expone al
  usuario a injuria y calumnia, y hace que la autoridad archive por falta de prueba.
- **Dependencias.** Todo es librería estándar de Python 3 a propósito, para que corra en el portátil
  de cualquiera y en un servidor viejo sin instalar nada.
- **Raspado de portales que lo prohíben.** Si el dato está en un dataset abierto, se usa el dataset.

## Estilo

- Español. Es una herramienta para ciudadanos colombianos.
- Los comentarios explican **por qué**, no qué. El código ya dice qué hace.
- Cuando corrijas algo que te costó descubrir, deja el hallazgo escrito en el comentario. La mitad
  de este repositorio son trampas del dataset documentadas al pasar por ellas.

## Antes de abrir el PR

```bash
python3 -m py_compile *.py
python3 -I centinela.py --ambito ambitos/tolima.json --detector C11
python3 revisar-repo.py .     # que tu commit no lleve tu identidad sin querer
```
