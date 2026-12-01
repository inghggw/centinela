# A quién se denuncia qué, y con qué escrito

> **Error que cuesta meses:** mandar el mismo escrito a las tres entidades. Cada una persigue una
> cosa distinta, con un estándar de prueba distinto, y la que no es competente archiva sin
> estudiar el fondo. Peor: una denuncia penal prematura, sin el expediente contractual, se archiva
> por atipicidad y **quema el caso** — reabrirlo después con pruebas es mucho más difícil que
> haber esperado.

## La regla de orden

1. **Primero el documento** (petición de acceso, plantilla 01). Un indicio de SECOP no es prueba.
2. **Después el control fiscal o disciplinario**, que investigan y tienen poderes que tú no
   tienes.
3. **La Fiscalía al final**, cuando ya hay un hallazgo de la Contraloría o un documento que
   muestre el dolo. No al revés.

## Tabla de competencias

| Qué sospechas | A quién | Qué persigue | Qué necesita para arrancar |
| --- | --- | --- | --- |
| Se pagó más de lo que vale, o se pagó algo que no se recibió | **Contraloría** (territorial si son recursos del municipio/departamento; General si son del presupuesto nacional, SGP o regalías) | Recuperar la plata: proceso de responsabilidad fiscal | Indicio de **detrimento patrimonial** cuantificado, aunque sea estimado |
| El funcionario incumplió sus deberes: no exigió pólizas, no supervisó, fraccionó, adjudicó mal | **Procuraduría** (o la Personería municipal, que es más rápida y más cercana) | Sancionar al servidor público: destitución, inhabilidad | Identificar **al funcionario** y la conducta. El `nombre_ordenador_del_gasto` de SECOP sirve para esto |
| Hay acuerdo entre oferentes para repartirse o simular competencia | **Superintendencia de Industria y Comercio** | Multar la colusión; también delación | Patrón de oferentes relacionados (detector C01) |
| Hay delito: peculado, contrato sin requisitos legales, interés indebido, cohecho | **Fiscalía** | Cárcel | Documento que muestre la conducta, no solo la anomalía estadística |
| El pliego está hecho a la medida y el proceso **sigue abierto** | **Colombia Compra Eficiente** + observación formal en el proceso | Que se corrija antes de adjudicar | Rapidez: sirve solo mientras el plazo corra |
| Obra inconclusa, pagada y abandonada | **Contraloría** + **acción popular** | Recuperar plata y forzar la terminación | Registro fotográfico y el acta de recibo |

**Un atajo real:** la **Personería municipal** es la vía más subestimada. Es gratuita, local, está
obligada a atenderte, y puede pedir el expediente contractual con más fuerza que un ciudadano.

## Escrito de denuncia (base común)

Ciudad, [FECHA]

Señor(a)
**[CONTRALOR DEPARTAMENTAL DEL TOLIMA / PROCURADOR REGIONAL / PERSONERO MUNICIPAL DE …]**
[DIRECCIÓN] / [CORREO]

**Referencia: denuncia por presuntas irregularidades en la contratación de [ENTIDAD] —
[DETECTOR Y Nº DE EXPEDIENTE].**

[NOMBRE], identificado con C.C. [CÉDULA], en ejercicio del derecho de petición y del deber
ciudadano de colaborar con la administración de justicia (art. 95 num. 7 de la Constitución),
pongo en su conocimiento los siguientes hechos.

### 1. Hechos

> Solo hechos verificables, en orden cronológico, cada uno con su fuente. Nada de adjetivos.
> El escrito gana fuerza por lo que puede comprobarse, no por el tono.

1. El [FECHA], la entidad [ENTIDAD], NIT [NIT], suscribió el contrato [REFERENCIA] con
   [PROVEEDOR], NIT/C.C. [DOC], por valor de [VALOR], cuyo objeto fue «[OBJETO]». Fuente:
   SECOP II, dataset `jbjy-vk9h` de datos.gov.co, consultado el [FECHA DE CONSULTA];
   enlace al proceso: [URL].
2. [SEGUNDO HECHO, con la misma estructura.]
3. [Y así.]

### 2. Qué patrón configuran estos hechos

[PEGAR AQUÍ el campo `hipotesis` del expediente, reescrito en primera persona y en tono
descriptivo. Ejemplo para C04: «La entidad celebró 27 contratos de mínima cuantía con el mismo
proveedor entre enero y octubre de 2026, por un total de $779.551.659. El objeto de todos ellos
corresponde a [X]. Solicito que se verifique si esta sucesión de contratos de mínima cuantía
correspondía a un objeto único que debió contratarse por una modalidad con pluralidad de
oferentes.»]

**Importante:** redáctalo como una **solicitud de verificación**, no como una afirmación de que
hubo corrupción. Es más honesto, es lo que el dato soporta, y además es inatacable: nadie puede
demandarte por pedir que se verifique un hecho público.

### 3. Normas que resultarían infringidas si se confirma

[PEGAR el campo `norma` del expediente.]

### 4. Pruebas que aporto

1. Expediente técnico `[CLAVE].json`, que contiene la consulta exacta a datos.gov.co, la fecha y
   hora de la consulta, el hash SHA-256 de la respuesta del servidor y las filas obtenidas. **La
   consulta es reproducible**: cualquiera puede repetirla y obtener lo mismo.
2. [Respuesta de la entidad a la petición radicada el …, si ya llegó.]
3. [Capturas del proceso en SECOP, con fecha visible.]

### 5. Pruebas que solicito se practiquen

> Esto es lo que más se olvida y lo que más rinde. La entidad de control tiene poderes que tú no
> tienes; úsalos pidiéndolos de forma concreta.

1. Requerir a [ENTIDAD] el expediente contractual completo de los contratos relacionados.
2. Requerir el Plan Anual de Adquisiciones y el presupuesto de la vigencia, para establecer los
   topes de menor y mínima cuantía aplicables a la entidad.
3. Practicar visita especial a la dependencia [X] para verificar la ejecución real del objeto.
4. Solicitar a la Cámara de Comercio el certificado histórico de [PROVEEDOR], con su fecha de
   matrícula, composición societaria y representantes legales.
5. Cotejar los precios unitarios pagados con los de contratos comparables de otras entidades.

### 6. Peticiones

1. Que se avoque conocimiento, se asigne número de expediente y **se me informe dicho número**.
2. Que se adelanten las indagaciones correspondientes.
3. Que, de hallarse mérito, se dé traslado a las demás autoridades competentes.
4. Que se me informe por escrito la decisión que se adopte, en los términos del artículo 14 de la
   Ley 1755 de 2015.

### 7. Notificaciones

Correo electrónico: **[CORREO]** · Dirección: [DIRECCIÓN] · Teléfono: [TELÉFONO]

Atentamente,

**[NOMBRE]** — C.C. [CÉDULA]

---

## Dos cautelas que conviene respetar

**Sobre nombrar personas.** Los datos de SECOP son públicos e incluyen nombres de representantes
legales, supervisores y ordenadores del gasto. Pero **un indicio estadístico no es una
imputación**, y publicar un nombre junto a la palabra corrupción sin el documento que lo sustente
expone a responsabilidad civil y penal por injuria y calumnia, y además le regala al investigado
una defensa fácil. Regla: en el escrito a la autoridad, los nombres van completos, porque la
autoridad necesita saber a quién requerir. **Fuera de ese escrito, hasta que haya un hallazgo en
firme, no.**

**Sobre tu seguridad.** Denunciar contratación en municipios pequeños no es un trámite neutro.
Antes de poner tu nombre en una denuncia territorial, vale saber que la Ley 1474 de 2011
(art. 67 y ss.) y la Ley 2195 de 2022 contemplan protección al denunciante, que la **denuncia
anónima es válida** si aporta pruebas verificables —y aquí las pruebas son consultas públicas que
cualquiera puede repetir, así que la denuncia funciona igual sin tu nombre—, y que hacerlo bajo
el paraguas de una **veeduría ciudadana** o de una organización ya constituida reparte el riesgo
en lugar de concentrarlo en una persona.
