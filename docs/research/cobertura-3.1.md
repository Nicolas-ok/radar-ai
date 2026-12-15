# Qué pasó con las 53 candidatas de RADAR

Revisión del 14 de diciembre de 2026. De 2.387 trabajos en las dos ventanas originales de arXiv, 56 llegaron al filtro editorial. Con las reglas 3.0 quedaron tres fichas completas y con 3.1 quedaron nueve. El cupo de diez no dejó afuera ninguna en estas pruebas.

## Diagnóstico

El denominador importa. Los 2.331 trabajos que no llegaron al filtro editorial no fueron revisados individualmente. De las 53 fichas pendientes, 46 no tenían una comparación interpretable, dos solo explicaban el objetivo y cinco daban una descripción incompleta. No encontramos un problema de traducción ni de cantidad de lugares.

En los pasajes revisados hay cifras que describen la prueba, máximos que no representan un caso habitual, porcentajes asociados a distintos métodos y resultados que son demostraciones matemáticas. Que un trabajo entre en la primera selección tampoco garantiza que el resumen alcance para escribir una noticia.

## Cambio

Se conserva el criterio científico y se añade una segunda lectura únicamente cuando el motor no resuelve la comparación. Se identifica la medida, el sentido del cambio, la unidad y el alcance de la cifra en una oración completa del original. Se permiten dos cambios coordinados solo cuando cada uno tiene su propia unidad y medida. Se conserva la cita literal. Quedan afuera las proyecciones, los intervalos ambiguos y los contrastes no resueltos. El sistema no necesita un modelo externo.

Las tres fichas anteriores se conservaron en ambos idiomas. Las seis recuperadas tienen las mismas cifras en ambas lenguas y sus citas se cotejaron con el título o resumen. De las 47 pendientes, 16 necesitan explicar una métrica especializada, 11 separar varias medidas, 10 precisar el alcance o comparador, cinco distinguir condiciones de resultados, tres explicar teoría y dos resolver contrastes. Es una clasificación manual del problema principal.

## Comparación por trabajo

| Conjunto | Trabajos | Candidatas | Fichas 3.0 | Fichas 3.1 |
|---|---:|---:|---:|---:|
| arXiv, febrero de 2026 | 500 | 6 | 0 | 1 |
| arXiv, septiembre de 2026 | 1.887 | 50 | 3 | 8 |
| ACL, NAACL y EMNLP 2025 | 4.203 | 204 | 2 | 4 |
| ACL, NAACL y EMNLP 2024 | 2.739 | 63 | 0 | 1 |
| Findings 2024 y 2025 | 5.763 | 211 | 4 | 5 |
| Control 2023, ACL, EMNLP y Findings | 4.278 | 60 | 0 | 0 |
| Control 2026, ACL, EACL y Findings | 7.968 | 410 | 15 | 17 |

**Resultado en los controles sin ajustes posteriores.** En 12.246 registros y 470 candidatas se pasó de 15 a 17 fichas, del 3,19 % al 3,62 % de las candidatas. Se conservaron las 15 fichas previas. No hubo pérdidas por cupo. Las dos incorporaciones fueron de Findings 2026. [FastDiSS](https://aclanthology.org/2026.findings-acl.870/) comunicó un máximo de 400 veces la velocidad de la referencia en sus pruebas de generación. [Plan, Verify and Fill](https://aclanthology.org/2026.findings-emnlp.1119/) comunicó un volumen de trabajo por unidad de tiempo de hasta 2,3 veces el de los métodos de referencia. El segundo dato no implica que una consulta individual haya tardado 2,3 veces menos. Se revisaron los pasajes originales de las dos fichas y la igualdad de las citas entre lenguas. Los resultados corresponden a lo declarado por los autores, sin réplica de sus experimentos.

### Qué verifican estos números

Los dos lotes de arXiv sirvieron para el desarrollo. Se procesaron los mismos archivos Atom guardados de la [auditoría de 3.0](evaluation.md). Las fechas describen los lotes de consulta. No se volvieron a verificar las fechas externas de cada registro. En ACL se comparan identificadores por volumen, sin afirmar que todos sean hallazgos distintos entre congresos. Cada volumen parte de un perfil temporal sin votos, sin llamadas a modelos y con el mismo reloj para los dos motores.

Las actas de 2024 y 2025 se usaron para validar y corregir el motor. En esos 12.705 trabajos hubo 478 candidatas y la cobertura pasó de 6 a 10. Por ejemplo, [un método de razonamiento](https://aclanthology.org/2025.emnlp-main.1638/) redujo más de un 70 % el costo de usar el modelo y mantuvo los aciertos según los autores. En [otro estudio](https://aclanthology.org/2025.findings-emnlp.393/) la primera extracción omitió que la aceleración máxima vino con una pequeña pérdida de precisión. Se añadió una prueba de regresión y se corrigió la ficha. Estas cifras son posteriores a esa intervención.

El código se congeló antes de las pruebas de 2023 y 2026. En 2023, 51 candidatas no tenían una comparación resuelta, tres solo permitían explicar el objetivo y seis no alcanzaban a formar una ficha. Solo una de las 60 contenía la expresión “percentage points”. Un porcentaje por sí solo no permite distinguir el valor final de una mejora relativa. No se forzó una cuota mínima.

### Reproducción

El [lector de evaluación](../../tests/audit_proceedings.py) usa los archivos XML públicos de [ACL Anthology](https://github.com/acl-org/acl-anthology/tree/master/data/xml). Las consultas nuevas a arXiv devolvieron HTTP 429. Se probaron los volúmenes long, short y main con resumen de ACL y EMNLP de 2023, ACL, NAACL y EMNLP de 2024 y 2025, ACL y EACL de 2026, además de todos los volúmenes de Findings de los cuatro años. Los XML no se guardan en Git. No se agregaron fuentes al producto.

Para cada versión, ejecutar el mismo lector con el directorio de esa versión en PYTHONPATH. Por ejemplo, si los archivos ya están en una carpeta temporal, se puede correr lo siguiente.

```sh
PYTHONPATH=. .venv/bin/python tests/audit_proceedings.py /ruta/temporal/*.xml > /ruta/temporal/resultados.jsonl
```

Para el ensayo se usa la fecha de incorporación del volumen como reloj común y la categoría interna de publicación primaria revisada para las actas. Así se aísla la lectura editorial de la antigüedad de los artículos. Es una reproducción offline, no una simulación de la llegada diaria. Las comparaciones son por URL de trabajo, antes y después del cupo. No se midió precisión científica global ni recuperación de todos los hallazgos valiosos. Eso requeriría una muestra con evaluación humana independiente.

## Revisión de las 53 fichas pendientes

Cada enlace abre el original. La clasificación es una revisión editorial de los pasajes elegidos por 3.0. El motivo principal es una interpretación de la comparación, no una etiqueta automática de calidad científica. Las categorías se excluyen entre sí. «Recuperada» indica que 3.1 publicó la ficha en las dos lenguas.

| Estudio | Salida de 3.0 | Estado en 3.1 | Lectura del pasaje |
|---|---|---|---|
| [2602.06900v1](https://arxiv.org/abs/2602.06900v1) | Sin resolver | Alcance | El máximo combina empate y ventaja sin identificar qué medida mejoró. |
| [2602.07521v1](https://arxiv.org/abs/2602.07521v1) | Sin resolver | Varias medidas | Velocidad, eficiencia energética y victorias tienen referencias distintas. |
| [2603.03290v1](https://arxiv.org/abs/2603.03290v1) | Sin resolver | Métrica | Los puntajes de calidad y el tiempo de ejecución no comparten una referencia explícita. |
| [2602.06800v1](https://arxiv.org/abs/2602.06800v1) | Sin resolver | Condición | Los porcentajes indican cuántas observaciones se entregaron, no el rendimiento obtenido. |
| [2602.07306v1](https://arxiv.org/abs/2602.07306v1) | Sin resolver | Varias medidas | Operaciones, esperas y volumen tienen rangos y máximos diferentes. |
| [2602.07070v1](https://arxiv.org/abs/2602.07070v1) | Sin resolver | Recuperada | La cantidad de parámetros bajó un 6,8 %. No equivale a un ahorro medido de energía. |
| [2609.14207v1](https://arxiv.org/abs/2609.14207v1) | Sin resolver | Varias medidas | Menos palabras y más aciertos en una tarea de comunicación. Hay que conservar ambas escalas. |
| [2609.11518v1](https://arxiv.org/abs/2609.11518v1) | Sin resolver | Alcance | 43 % es un nivel y 106 % es una ganancia relativa. Hay otra comparación con 70 %. |
| [2609.07883v1](https://arxiv.org/abs/2609.07883v1) | Sin resolver | Alcance | Dos factores remiten a referencias anteriores que faltan en el pasaje. |
| [2609.09356v1](https://arxiv.org/abs/2609.09356v1) | Sin resolver | Métrica | Dos índices diferentes. Interpretar la cobertura como precisión cambiaría el sentido. |
| [2609.09925v1](https://arxiv.org/abs/2609.09925v1) | Sin resolver | Varias medidas | Cuatro pruebas. Solo una explica el denominador de la tasa de éxito. |
| [2609.08496v1](https://arxiv.org/abs/2609.08496v1) | Solo objetivo | Varias medidas | La preferencia de los usuarios y la precisión del movimiento son resultados distintos. |
| [2609.12409v1](https://arxiv.org/abs/2609.12409v1) | Sin resolver | Métrica | Dos medidas de localización y dos ventajas. No son proporciones de operaciones correctas. |
| [2609.14327v1](https://arxiv.org/abs/2609.14327v1) | Sin resolver | Métrica | La variabilidad física y la del puntaje se miden por separado. No equivalen al rendimiento industrial. |
| [2609.14413v1](https://arxiv.org/abs/2609.14413v1) | Sin resolver | Condición | Se cuentan conexiones resueltas. No se midió una mejora equivalente en productividad. |
| [2609.13134v1](https://arxiv.org/abs/2609.13134v1) | Sin resolver | Alcance | Las cifras proceden de un modelo analítico bajo límites de energía. |
| [2609.11412v1](https://arxiv.org/abs/2609.11412v1) | Solo objetivo | Varias medidas | El error baja al quitar dos capas y vuelve a subir al quitar otras dos. |
| [2609.11872v1](https://arxiv.org/abs/2609.11872v1) | Sin resolver | Métrica | Dos cohortes y dos intervalos de error cuadrático. |
| [2609.09477v1](https://arxiv.org/abs/2609.09477v1) | Sin resolver | Métrica | La coincidencia entre contornos y las correcciones sucesivas requieren explicar el límite en imágenes sin retocar. |
| [2609.13798v1](https://arxiv.org/abs/2609.13798v1) | Incompleta | Teoría | Cota inferior bajo supuestos matemáticos, sin efecto empírico directamente comparable. |
| [2609.13659v1](https://arxiv.org/abs/2609.13659v1) | Sin resolver | Contraste | La subida aparente mide el sesgo al separar los datos y no una mejora del clasificador. |
| [2609.13776v1](https://arxiv.org/abs/2609.13776v1) | Sin resolver | Métrica | La variación de un índice combinado no mide cuántas respuestas más se acertaron. |
| [2609.12173v1](https://arxiv.org/abs/2609.12173v1) | Sin resolver | Métrica | El error cuadrático se compara por separado durante el ajuste y en datos reservados. |
| [2609.12826v1](https://arxiv.org/abs/2609.12826v1) | Sin resolver | Condición | Se amplió el catálogo de categorías del conjunto de datos. |
| [2609.11135v1](https://arxiv.org/abs/2609.11135v1) | Sin resolver | Métrica | La reducción máxima del error cuadrático depende del horizonte y del escenario. |
| [2609.14247v1](https://arxiv.org/abs/2609.14247v1) | Sin resolver | Alcance | Aceleración de una configuración concreta con cambios de precisión numérica. |
| [2609.11527v1](https://arxiv.org/abs/2609.11527v1) | Sin resolver | Condición | Menos entradas del modelo no equivale a menos tiempo. El otro valor es un índice compuesto. |
| [2609.12623v1](https://arxiv.org/abs/2609.12623v1) | Sin resolver | Recuperada | La tasa media de pruebas superadas subió 44,5 puntos porcentuales en una evaluación de voz. La segunda usa otra escala. |
| [2609.11414v1](https://arxiv.org/abs/2609.11414v1) | Sin resolver | Alcance | Dos mejoras con dos referencias. No se distingue un cambio relativo de uno en puntos. |
| [2609.13836v1](https://arxiv.org/abs/2609.13836v1) | Sin resolver | Varias medidas | La velocidad máxima depende de dos familias distintas de métodos. |
| [2609.11209v1](https://arxiv.org/abs/2609.11209v1) | Sin resolver | Varias medidas | Calidad en puntos, tiempo añadido y costo de compresión con escalas distintas. |
| [2609.13892v1](https://arxiv.org/abs/2609.13892v1) | Incompleta | Teoría | El teorema depende de supuestos sobre distribuciones y aproximaciones. |
| [2609.09055v1](https://arxiv.org/abs/2609.09055v1) | Sin resolver | Alcance | Se declara una ventaja sin identificar la medida en el pasaje. |
| [2609.11360v1](https://arxiv.org/abs/2609.11360v1) | Sin resolver | Métrica | Los valores mezclan coincidencia de regiones y aciertos en distintos subconjuntos. |
| [2609.09662v1](https://arxiv.org/abs/2609.09662v1) | Sin resolver | Varias medidas | No queda claro si el máximo también aplica a la reducción de consumo. |
| [2609.13815v1](https://arxiv.org/abs/2609.13815v1) | Sin resolver | Contraste | El máximo de coincidencias exactas viene acompañado de una advertencia sobre el indicador de reconocimiento. |
| [2609.14142v1](https://arxiv.org/abs/2609.14142v1) | Sin resolver | Recuperada | La proporción de aciertos subió 31,7 puntos al usar cálculos deterministas en preguntas sobre series de datos. |
| [2609.12265v1](https://arxiv.org/abs/2609.12265v1) | Sin resolver | Alcance | Se distinguen dos niveles de dificultad, pero no se nombra la medida de los porcentajes. |
| [2609.14567v1](https://arxiv.org/abs/2609.14567v1) | Sin resolver | Varias medidas | Dos referencias para cada una de tres medidas con unidades distintas. |
| [2609.14180v1](https://arxiv.org/abs/2609.14180v1) | Incompleta | Alcance | Se informan dos niveles de clasificación sin una diferencia atribuible frente a otra opción. |
| [2609.12337v1](https://arxiv.org/abs/2609.12337v1) | Incompleta | Teoría | Demostración para un modelo asintótico. No prueba el mismo efecto en un sistema desplegado. |
| [2609.10239v1](https://arxiv.org/abs/2609.10239v1) | Sin resolver | Varias medidas | La espera y el costo tienen cotas inferiores y se citan varias referencias. |
| [2609.08303v1](https://arxiv.org/abs/2609.08303v1) | Sin resolver | Métrica | Cuatro índices especializados no equivalen a una tasa de detección clínica. |
| [2609.13486v1](https://arxiv.org/abs/2609.13486v1) | Sin resolver | Recuperada | El recuento de parámetros activos bajó un 59 % y preparar la consulta llevó un 18 % menos de tiempo. |
| [2609.12144v1](https://arxiv.org/abs/2609.12144v1) | Sin resolver | Métrica | Dos niveles y dos aumentos aproximados en aciertos e índice combinado. |
| [2609.12834v1](https://arxiv.org/abs/2609.12834v1) | Sin resolver | Condición | Las cantidades indican el tamaño del conjunto de entrenamiento. |
| [2609.13543v1](https://arxiv.org/abs/2609.13543v1) | Sin resolver | Métrica | La corrección de acciones y la precisión diagnóstica son medidas distintas. |
| [2609.16054v1](https://arxiv.org/abs/2609.16054v1) | Sin resolver | Métrica | Dos distancias de seguimiento en simulación, tamaño del modelo y velocidad en otro equipo. |
| [2609.13816v1](https://arxiv.org/abs/2609.13816v1) | Sin resolver | Alcance | El puntaje global y el máximo de un subgrupo no son intercambiables. |
| [2609.13559v1](https://arxiv.org/abs/2609.13559v1) | Sin resolver | Recuperada | Las emisiones operativas se dividieron por cuatro en promedio. La comparación cubre el uso, no el ciclo de vida. |
| [2609.11029v1](https://arxiv.org/abs/2609.11029v1) | Sin resolver | Métrica | Se midió la longitud del texto memorizado. No es una tasa de privacidad. |
| [2609.11375v1](https://arxiv.org/abs/2609.11375v1) | Incompleta | Métrica | Dos puntajes ponderados y una diferencia de clasificación en uno de ellos. |
| [2609.13805v1](https://arxiv.org/abs/2609.13805v1) | Sin resolver | Recuperada | El tiempo de entrenamiento se redujo más del 70 %. No se midió la duración de una carga eléctrica. |
