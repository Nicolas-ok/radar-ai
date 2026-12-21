# RAD-36 a RAD-41 · Comparaciones y validación histórica

**Decisión del 18 de diciembre de 2026.** Mantener P1 en pausa. La versión 4.4.0 recuperó ejemplos conocidos, pero no incorporó investigaciones en las fechas independientes de cada pasada. La falta de nuevas selecciones limita lo que puede decirse sobre el ruido. La mejora comprobada es local y no demuestra mayor cobertura general.

## Cambios

- RAD-36 a RAD-38. [Comparaciones](../../radar/tradeoffs.py) separa ahorro y caída de calidad, porcentajes relativos y puntos porcentuales. La correspondencia entre dos pruebas y dos pérdidas exige orden explícito. Cuando la frase incluye tasas inicial y final y una diferencia en puntos, se comprueba la resta decimal.
- RAD-39. [Lectura bilingüe](../../radar/results.py) conserva cifras, alcance y evidencia. Para ciertos resultados sin plantilla completa, [el extracto original](../../radar/conditions.py) exige una comparación con referencia, métrica, efecto y contexto. Esta vía se usa en inglés o con la opción bilingüe. No cambiaron los umbrales ni el máximo de diez.
- RAD-40. [Ingreso](../../radar/feeds.py) contrasta el mes del identificador moderno con la fecha de una primera versión de arXiv. Las incompatibilidades se omiten con aviso. Se eligió un margen de tres días a ambos lados del mes para no descartar automáticamente anuncios cercanos al cambio de mes. No se asignan fechas a partir de identificadores ni se corrigen retrospectivamente los archivos personales. Las revisiones quedan fuera del control.
- RAD-41. [Regresiones sintéticas](../../tests/test_tradeoffs.py), [etiquetas de evaluación](../../tests/controls_recovery41.csv) y [comparador](../../tests/audit_recovery.py). Los controles no alimentan el producto.

## Protocolo y límites

Comparé contra una copia previa de 4.3.0. En cada corte, ambos motores de lectura recibieron las mismas decisiones y el mismo reloj. Verifiqué conjuntos de candidatos, fichas completas, identificadores y orden de selección, desplazamientos, títulos similares y presencia de citas en el original. El filtro temporal se midió aparte para no atribuirle cambios del ranking.

Se reconstruyeron diez ediciones parciales con publicaciones reales. Cada consulta histórica de arXiv cubrió martes a jueves hasta las 23.59 UTC, con un máximo de 500 envíos recientes de cs.AI, cs.RO y cs.LG. Se conservaron primeras versiones con texto y se complementaron con registros fechados disponibles en el archivo del 18 de diciembre. Faltan canales, arrastre semanal y votos de esos días. Por eso las portadas vacías no representan necesariamente la experiencia de esos días en producción.

De 3.824 registros iniciales, la evaluación excluyó 217 con mes incompatible, incluidos tres solapamientos con muestras anteriores. Quedaron 3.465 registros de arXiv y 142 de otras fuentes. La regla de producción habría separado 199 y permitido 18 dentro del margen. Los 18 eran del corte del 30 de julio. Repetirlo con ellos elevó de nueve a diez los estudios elegibles y mantuvo la portada vacía. No se verificó la causa de las discordancias.

Antes de mirar la selección de cada lote, etiqueté los primeros cinco estudios elegibles por URL de cada fecha a partir de título y pasaje. P identifica un resultado prioritario para evaluar en portada y R un caso para reservar o revisar. Es un juicio editorial individual, sin segundo evaluador. No es una muestra aleatoria ni una estimación de precisión global.

## Resultado fuera de la muestra de diseño

Cada fila muestra el resultado en la primera evaluación de esa fecha. Las columnas de portada son iguales para ambas versiones. Agosto y septiembre se usaron después para ajustar la segunda pasada. Julio permaneció separado hasta congelar esas reglas.

| Cierre de 2026 | Entradas | Estudios elegibles | Historias ES | Historias bilingües | Estudios bilingües |
|---|---:|---:|---:|---:|---:|
| 20 ago | 356 | 14 | 0 | 0 | 0 |
| 27 ago | 344 | 13 | 0 | 0 | 0 |
| 3 sep | 384 | 20 | 0 | 1 | 0 |
| 10 sep | 387 | 13 | 0 | 1 | 0 |
| 17 sep | 383 | 11 | 0 | 0 | 0 |
| 24 sep | 385 | 16 | 0 | 1 | 1 |
| 9 jul | 338 | 10 | 0 | 0 | 0 |
| 16 jul | 342 | 12 | 0 | 0 | 0 |
| 23 jul | 357 | 12 | 0 | 0 | 0 |
| 30 jul | 331 | 9 | 0 | 0 | 0 |
| Total | 3.607 | 130 | 0 | 3 | 1 |

En la selección bilingüe, 125 estudios quedaron fuera por falta de ficha válida o cita admisible, dos por plantilla sin titular específico y dos por puntaje. Entró uno que ya aparecía antes. Ninguno quedó fuera por cupo. No hubo desplazamientos ni pares marcados como similares. La única investigación elegida estaba fuera de los 50 controles.

- Primera pasada, agosto y septiembre. Ninguno de los 11 prioritarios ni de los 19 reservados apareció. La segunda pasada recuperó en castellano SciWalker, que ya estaba en inglés. La mejora es de idioma y se observó después de analizar esa muestra.
- Segunda pasada, julio. Ninguno de los nueve prioritarios ni de los 11 reservados apareció con ninguno de los motores. No se puede calcular la precisión de las novedades porque no hubo novedades.

## Casos de diseño y comprobación en vivo

Al repetir los [ocho cortes de octubre y noviembre](validacion-multifecha-2026-12-18.md), la versión final añadió en español [ExLabel](https://arxiv.org/abs/2610.39417v1), [CHAC](https://arxiv.org/abs/2611.25587v1) y [RoboField](https://arxiv.org/abs/2611.36161v1). La bilingüe incorporó también un [extracto sobre adaptación de modelos](https://arxiv.org/abs/2610.30760v1). No hubo desplazamientos. Estas fechas se conocen desde el diseño y no son controles independientes.

En CHAC, cada reducción de llamadas sigue vinculada a su propia pérdida de éxito. En ExLabel se distinguen la tasa de resolución y la ventaja respecto de la referencia. En RoboField se conserva la diferencia en la carga final junto al ahorro de tiempo. Son resultados declarados por los autores, sin réplica independiente.

La sincronización nueva del 18 de diciembre a las 10.54 de Buenos Aires obtuvo 3.912 publicaciones de 23 fuentes, con 11 avisos. Con el reloj de lectura a las 10.56, ambas versiones mostraron tres estudios en castellano y ocho historias bilingües, incluidas las tres investigaciones. El control no indicó duplicados, pérdidas ni citas ausentes. Se usó un perfil temporal sin inferencia. Esta fecha ya se usó en la iteración anterior.

## Qué resolver después

Al omitir únicamente la comprobación de ficha en memoria para cada prioritario por separado, seis de veinte llegaron a portada. Entre ellos están [Loom](https://arxiv.org/abs/2609.02649v1), que compara costo y rendimiento en cuatro conjuntos, y [ADM-Planner](https://arxiv.org/abs/2609.29212v1), que separa seis episodios en vivo de sesenta ensayos simulados. La simulación no comprueba que el texto generado sea publicable.

Conviene revisar cómo se selecciona el pasaje que vincula cada condición, métrica y referencia antes de sumar más plantillas. Para los otros catorce casos, mejorar solo la ficha tampoco garantizó un lugar. No bajar los umbrales sobre la base de estos datos. Las diez fechas ya examinadas pasan a ser material de desarrollo.
