# Comprobaciones del 11 de diciembre de 2026

macOS Intel, Darwin 25.6.0, Python 3.14.5, entorno nuevo del proyecto, radar-lector 0.2.0. Se instaló en modo editable. No se modificó el perfil personal.

## Uso real

En una sincronización HTTPS a las 19:54 de Buenos Aires los cuatro canales devolvieron XML válido, fechas y enlaces. Se conservaron 750 de 750 entradas de arXiv, 49 de 50 de MIT, 1327 de 1459 de OpenAI y 100 de 100 de Google DeepMind. Los descartes de adquisición incluyen duplicados y enlaces fuera de las rutas admitidas. Se consultaron 2 de 5 originales de OpenAI. Por eso la cobertura figura como parcial. Después se ajustó la prioridad de esas consultas y se reevaluó la copia, sin repetir descargas dentro del intervalo.

Con la política 2.2 se agruparon 2226 registros en 2224 trabajos. Hubo ocho aptos, de los que tres excedieron el cupo. La revisión de los cinco primeros contrastó sus extractos con los resúmenes de [agentes de datos](https://arxiv.org/abs/2612.16865), [geología](https://arxiv.org/abs/2612.16149), [privacidad](https://arxiv.org/abs/2612.16802), [coordinación de agentes](https://arxiv.org/abs/2612.16607) y [diseño de aceros](https://arxiv.org/abs/2612.15802). Se verificó correspondencia textual. No se reprodujeron experimentos.

Dos descartes sobre [entrenamiento de redes](https://arxiv.org/abs/2612.16729) y [mezcla de expertos](https://arxiv.org/abs/2612.16587) revelaron vocabulario técnico ausente. Se amplió el reconocimiento de IA y ambos quedaron en seguimiento. También se revisó el [informe de reconstrucción molecular](https://openai.com/index/reconstructing-molecular-structures-with-ai/). El copete disponible en el perfil no bastó para seleccionarlo. Esta muestra no permite estimar precisión real.

Desde otra carpeta, siete procesos nuevos por comando con esa caché, sin conexión y con salida capturada, dieron medianas de 224 ms para `radar --offline` y 236 ms para `python -m radar --offline`. La portada en pseudo-TTY ocupó 24 líneas y hasta 79 columnas. En una copia de la base quedaron cinco lugares, una lectura, un guardado y un voto útil. Se verificó la integridad SQLite y que el perfil de referencia siguiera sin lugares consumidos.

## Pruebas aisladas

Pasaron 65 pruebas con unittest, Ruff, la comprobación del plist y 15 de 15 escenarios sintéticos del control de aceptación provisto, con dos permutaciones por escenario. El control solo valida el modo base.

| Lote sintético | Aciertos de portada | Recuperados antes del cupo | Falsos positivos | Omisiones del filtro | Sin cupo |
| --- | --- | --- | --- | --- | --- |
| Calibración | 2/2 | 2/3 | 0 | 1 | 0 |
| Prueba | 5/5 | 6/7 | 0 | 1 | 1 |

Sin duplicados ni imprescindibles ausentes en esos dos lotes. La omisión de prueba fue una comparación de errores en materiales expresada sin verbo de cambio. La política conservadora la dejó en seguimiento. Estos lotes pequeños se prepararon para la comparación v2 después de la implementación inicial de la base. No constituyen una evaluación externa ciega.

La base hizo cero llamadas y consumió cero tokens de inferencia. Con dobles locales se verificaron el presupuesto, la caché, las correcciones y el circuito híbrido. No había modelo local configurado. Consumo real y calidad comparativa con Ollama, utilidad del castellano y errores factuales evaluados por personas quedan pendientes. El consumo de desarrollo no está disponible.

## Lectura editorial 1 · 12 de diciembre de 2026

La migración 5 agrega las marcas reversibles de claridad. Los votos temáticos y las decisiones anteriores se conservan. La versión de lectura se registra en las nuevas asignaciones de portada. Las explicaciones de uso son posibilidades editoriales. Los números, sus unidades y las condiciones se contrastan con el pasaje citado. No se activa ningún modelo.

En un perfil temporal se compararon el código anterior y el nuevo sobre las mismas entradas de arXiv. De 295 trabajos de diciembre ajenos al perfil, 3 pasaron la selección científica. Los dos del lote de desarrollo pasaron de cero fichas completas a dos. El tercero, del lote reservado, quedó en el archivo. En una muestra histórica exploratoria de 498 trabajos se amplió la gramática y por eso no se considera una prueba independiente.

El lote independiente final se obtuvo de arXiv con las categorías cs.AI, cs.LG y cs.RO entre el 2 y el 4 de noviembre, orden descendente de envío y máximo de 1000. La evaluación histórica usa la fecha más reciente del lote, 4 de noviembre de 2026 a las 23:54:35 UTC. Se excluyó un trabajo del perfil existente. De 999 quedaron 345 descartados, 620 en seguimiento y 34 aptos según el filtro científico. De esos 34 pasaron de cero a una ficha con las cuatro secciones. Otras cuatro conservaron una lectura breve y 29 quedaron fuera de portada. El costo de la cautela es una menor cobertura. Estas cifras miden estructura, no comprensión humana ni validez científica.

Para repetir la medición sobre un RSS o Atom de arXiv guardado, ejecutá `.venv/bin/python -m tests.audit_plain archivo.xml`. La herramienta trabaja sin red, sin consultar el perfil ni filtrar trabajos conocidos. Sobre el archivo completo de 1000 entradas se suma un caso en seguimiento. El informe conserva enlaces, pasajes y un campo de revisión humana sin completar. Los casos de `tests/test_plain.py` son ejemplos sintéticos independientes.

## Lectura 3 · 12 de diciembre de 2026

La tarea y la medida son decisiones independientes. El motor busca una única tarea respaldada por el título, un objetivo explícito o el pasaje medido. Evita asignar resultados de tareas auxiliares o contradictorias. Si no puede leer la medida, conserva el estado incierto y puede mostrar el propósito en la semana sin añadirlo a portada. Las consecuencias y aplicaciones son interpretaciones editoriales. Este vocabulario acotado no equivale a comprensión general.

Se compararon las dos versiones con los mismos resúmenes originales. Con el lote de octubre se contextualizó la noticia de atribución de textos. Las consultas históricas de septiembre fallaron y el RSS del sábado no contenía artículos. Se usaron los campos de autor de Hugging Face Papers, sin resúmenes de IA, deduplicando por trabajo y excluyendo el perfil y las muestras anteriores. Se evaluó cada trabajo una hora después de su fecha de publicación en una reproducción histórica. No se midió la selección conjunta por cupo.

- Desarrollo, días laborables del 7 al 18 de septiembre. Entre 276 trabajos, 7 aptos y un publicable. Se añadieron cinco explicaciones parciales en el archivo.
- Comprobación independiente, días laborables del 3 al 28 de agosto. Entre 612 trabajos, 32 aptos, cuatro publicables antes y después, dos explicaciones parciales nuevas. Ninguna mejora de cobertura de portada demostrada. Sin estudio de comprensión con lectores.

La auditoría de RSS y Atom en tests.audit_plain distingue contextualized y purpose_only de complete. Las pruebas de tests.test_meaning usan datos sintéticos.

## Recuperación local con MiniLM

El catálogo inglés de 21 tareas se compara con el título y los primeros 480 caracteres del resumen. Se normalizan los vectores tras promediar los tokens sin relleno. Se requiere coseno mínimo 0,50, margen mínimo 0,05 frente a la siguiente opción y respaldo de la acción en el título o en una oración completa de objetivo. Las asignaciones son sugerencias, no probabilidades ni verificación científica. Las reglas siguen decidiendo qué se publica. Los tests de tests/test_semantics.py usan dobles y una ruta inexistente, sin red.

Ensayo local real con resúmenes originales de Hugging Face Papers, deduplicados por identificador y excluyendo los lotes de agosto y septiembre. Se evaluó cada estudio una hora después de la fecha publicada en una reproducción histórica. En julio (6–17, días laborables, 236 trabajos), el criterio inicial confundió lectura de documentos con generación de imágenes. Se agregó el requisito de una acción explícita. En junio (1–26, días laborables, 815 trabajos, excluido julio) hubo 42 aptos, 502 en seguimiento y 271 rechazados. Se detectaron dos sugerencias, una basada en antecedentes ajenos al propósito. Al limitar la acción al título o al objetivo, quedó una en seguimiento y ninguna entre los aptos. Junio pasó a ser muestra de desarrollo al corregir ese fallo. Sin validación independiente del umbral final ni evidencia de mejora en cobertura de portada. Una etiqueta de tarea aislada no basta para certificar que una explicación sea útil.

## Pliego · afinidad-2 y lectura-4

Reproducción en memoria del 13 de diciembre de 2026 con publicaciones reales de la
sincronización anterior, el archivo reciente de arXiv y ocho votos asociados por
título. Se reconstruyó una edición sin cupos previos. Antes y después hubo 18
candidatas publicables y las mismas diez seleccionadas en el mismo orden.
La clasificación del tema principal pasó de siete a nueve etiquetas distintas
entre esas diez al ampliar el vocabulario. Eso no demuestra más diversidad real.
No se midieron comprensión, sorpresa ni satisfacción con lectores.

Con personalización activa se respetan los lugares fijados y los tres primeros
puestos. Ante un tema repetido, otro tema puede adelantarlo hasta un punto.
Para el último lugar, si persiste una repetición, se admite hasta dos puntos de
diferencia para un artículo apto, sin leer ni votar, con uso y límite explícitos.
Se excluyen de esa búsqueda temas votados o presentes en la edición actual o
las siete jornadas anteriores. Los votos y el puntaje científico no se reescriben.
Los casos de concentración y descubrimiento de tests.test_preferences.Balance
son sintéticos. La prueba de vista previa también utiliza un doble.

## Recuperación semanal · regla 2.6

El 13 de diciembre de 2026 se consultaron los 13 canales desde un perfil vacío.
Se reprodujo la misma ingesta en memoria con y sin la página complementaria.
De 1.587 registros iniciales, 30 tenían fecha dentro de 72 horas. Hubo 28
grupos en ventana (7 descartados, 19 en seguimiento, 2 aptos). Uno llegó a
portada. Ambos RSS de arXiv respondieron sin anuncios.

La consulta de cs.AI, cs.LG y cs.RO recuperó 499 primeras versiones recientes
de 500 entradas. Ninguna tenía menos de 72 horas. Pasaron 15 el filtro
científico y 11 el editorial. Entraron nueve en la sección semanal, además
del hallazgo de hoy. Se volvió a ordenar en memoria con ocho votos coincidentes
por identificador, sin trasladar el historial de lecturas. No se midió la
satisfacción. Esta muestra contiene investigaciones vistas en pruebas anteriores.

Control histórico separado con fecha de corte 4 de diciembre de 2026 00 UTC.
Se consultaron en Atom las mismas dos combinaciones de categorías, con
submittedDate entre 23 y 29 de noviembre inclusive, orden descendente y tope
de 500 por consulta. Se reprodujo la ingesta de las respuestas reales con un
doble de transporte. Quedaron 451 y 466 primeras versiones de hasta siete días,
772 trabajos distintos, 28 aptos científicos y dos resúmenes que superaron el
control básico, ambos sin ficha completa. Cero aportes automáticos a la portada.
El control solo mide la reserva de arXiv. No se consultaron los demás canales
para esa fecha. La mejora no garantiza diez historias todos los días.

Los tests de recuperación usan datos sintéticos. Comprueban la separación de
ventanas, caducidad, versiones, duplicados, retiros, errores y cupos.

## Auditoría editorial 2.6 → 2.7

Se reprodujeron dos respuestas Atom reales por semana, con transporte sustituido,
archivo temporal vacío, sin votos ni inferencia. Para repetir cada corrida con
las capturas locales usar `.venv/bin/python -m tests.audit_week CORTE IA.atom APLICACIONES.atom`.
Cada consulta cubre siete días desde el lunes indicado, hasta 500 entradas por
canal de arXiv ordenadas por envío descendente. Corte a medianoche UTC once días
después del inicio. Se compara por trabajo, con el filtro científico previo a
la regla de edad. Ficha completa exige resumen, uso, contexto, límite y evidencia.
En estas muestras todas las completas entraron en la reserva semanal del ensayo.

| Inicio de semanas de 2026 | Trabajos | Aptos | Completas |
|---|---:|---:|---:|
| 23 nov, desarrollo | 772 | 28 → 34 | 0 → 4 |
| 2, 9 y 16 nov, primera iteración | 2253 | 68 → 78 | 8 → 8 |
| 4, 11, 18 y 25 may, desarrollo posterior | 2285 | 86 → 102 | 3 → 2 |
| 6, 13 y 20 abr, control final | 1637 | 63 → 75 | 3 → 3 |

De los 772 iniciales, 361 carecían de señal explícita de IA reconocida y
383 no superaban el control de resultado respaldado. Solo dos de los 28 aptos
superaban el resumen básico. En 2.7 pasan cinco, cuatro con ficha completa.
Noviembre y mayo se usaron para iterar y no son controles finales. En mayo
se retiran dos comparaciones ambiguas y entra una aceleración con máximo explícito.
En abril se recupera 2604.22446 y se retira 2604.22479. Queda una limitación
en 2604.23530, donde ambas versiones muestran un ahorro de una prueba sin
distinguir el de la segunda. Conservar abril fuera del ajuste de esta versión.
La revisión de pasajes fue puntual. No se midió precisión global ni se demostró
una mejora neta en fichas independientes. No extrapolar a los trece canales.

## Extracción estructurada 2.8 frente a 2.7

Se guardó una copia del paquete 2.7 antes de modificarlo. Misma reproducción
de tests.audit_week descrita arriba para ambas versiones, sin inferencia ni votos.
Se comparan IDs, resúmenes, fichas completas y selección. Ningún solapamiento
por ID o título sin distinción de mayúsculas entre el control final y las
muestras anteriores, incluidos los 6947 trabajos históricos.

| Muestra de 2026 | Trabajos | Aptos | Resumen básico | Completas y seleccionadas |
|---|---:|---:|---:|---:|
| 1, 8, 15 junio, desarrollo | 1776 | 71 | 11 → 12 | 4 → 5 |
| Dirigida enero-marzo, desarrollo | 194 | 16 | 2 → 2 | 1 → 1 |
| 3, 10, 17 agosto, control independiente | 1921 | 66 | 10 → 10 | 6 → 6 |

Para la dirigida se sumó al filtro de categorías una disyunción de frases en
el resumen (inference cost, peak memory, token usage, pass@1, inference latency,
total cost), hasta 500 por consulta en todo el trimestre. Se agruparon las entradas
por semanas desde el 1 de enero antes de aplicar los cortes. Muestra sesgada
hacia esas medidas. No usar para estimar rendimiento general.

La primera iteración no cambió junio ni la dirigida. Tras ampliar el soporte
de pares se recuperó 2606.21973, con dos magnitudes verificadas en el resumen.
La regresión histórica 2604.23530 conserva ambos ahorros. En agosto no hubo
cambios de resumen ni de fichas completas. No se demuestra mayor cobertura
independiente ni se mide comprensión humana. El filtro científico sigue igual.

Referencias de implementación consultadas, sin ejecutar ni instalar sus paquetes

- [Crawly](https://github.com/lokeshsk/crawly/blob/5f088c010fa607a6de34d328920a0102d30eb974/crawly_core/ai_engine.py#L254-L303)
  separa campos pero su ruta extractiva puede elegir una frase por posición.
- [arDive](https://github.com/rohankosalge/arDive/blob/7fde91f89d7bcd4fddd025e609a5da4622e318e5/ardive/llm.py#L33-L40)
  delega la explicación en el modelo mediante una instrucción de estilo.

RADAR utiliza relaciones tipadas transitorias con pasaje literal, magnitud,
calificador, medida, condición y referencia cuando constan. El traductor
determinista reconoce un conjunto limitado de construcciones en inglés.
Las comparaciones con una tercera cifra de contrapartida siguen fuera del
nuevo extractor. Una abstención conserva la ruta previa de 2.7.

## Comparación local de embeddings con 2.8 congelado

Tres semanas de arXiv desde 6, 13 y 20 de octubre de 2025. Mismas dos
consultas y corte de reserva a los once días. Respuestas Atom reales, transporte
sustituido. Tras recent y agrupación por trabajo y título quedaron 1439
trabajos. Para evaluar la función de lectura se reprodujo cada grupo una hora
después de publicarse (el módulo no se ofrece para weekly). Sin votos. 64
aptos, 762 en seguimiento. Se midió resolve con pasaje y sin él como referencia
de tarea, no como métrica de publicación. Tres fichas completas entre los aptos.

Catálogo inglés existente de 21 acciones, título y 480 caracteres, truncado a
160 tokens. CPU Intel, ONNX Runtime 1.19.2, tres hilos, lotes de cuatro.
MiniLM existente con media enmascarada. E5 con prefijo query en ambos lados
y media enmascarada. BGE con vector inicial sin instrucción. Normalización L2.
Se usaron los pesos ONNX cuantizados Xenova/bge-small-en-v1.5 en
ea104dacec62c0de699686887e3f920caeb4f3e3 y Xenova/e5-small-v2 en
02af79985278377e65c724a76275707cb0333c70 con verificación SHA-256.
No se instalaron dependencias, activaron preferencias ni cambiaron reglas.

Referencia exploratoria de la tarea central asignada por el asistente antes
de abrir las predicciones, a partir de títulos y pasajes seleccionados. Nueve
de 64 con encaje claro. Sin segundo evaluador. La asignación es discutible en
estudios de varias tareas. 2.8 asignó seis, cuatro coincidencias. Si se fuerza
una tarea en los nueve, MiniLM coincide en cinco y BGE y E5 en seis cada uno.
Al aplicar candidate, accept y anchor existentes (0,50 y margen 0,05), solo
BGE agrega una coincidencia entre los 54 candidatos aptos, 2510.21388.
Se repitió en lote de 54. Tiempos de proceso con carga y catálogo para 826 y
54 respectivamente, una corrida por lote en segundos. MiniLM 10,60 y 2,02.
BGE 18,50 y 2,31. E5 15,97 y 2,58. Prueba directa de trabajadores sin límite
de tiempo. Los tres lotes grandes superan los 10 s del adaptador. No se midió
memoria máxima. En seguimiento MiniLM y E5 sugieren una tarea cada uno, BGE
nueve, algunas confunden clasificación de video con imágenes. No se etiquetó
el seguimiento. Los umbrales heredados no están calibrados entre modelos.
La recuperación de un tema no certifica cifras ni modifica la publicación.

## Estabilización 2.9

[Auditoría y límites de los 4571 trabajos](docs/evaluation.md). La revisión endurece la distinción entre magnitud de cambio y nivel absoluto. La reducción de cobertura se informa por separado del cupo.
