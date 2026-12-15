# Selección de textos en inglés · 14 de diciembre de 2026

La edición conserva el motor de RADAR 4.0 para las relaciones conocidas. Para las demás notas en inglés compara pasajes completos del original. Favorece frases que se entienden solas, contienen palabras distintivas del título y no dependen de una introducción comercial. Si un pronombre pierde su referente, intenta recuperar la frase anterior. Revisa si la frase siguiente restringe el alcance. Conserva la evidencia y evita acortar un título cuando se perderían nombres o condiciones detectables.

La selección se ejecuta localmente al leer. No entrena modelos, no requiere descargas y no modifica el ranking. Las citas son fragmentos del texto limpio guardado por RADAR. El cotejo de fragmentos no demuestra que la interpretación sea correcta. Los patrones anteriores de redacción especializada siguen activos. Los ensayos de [comprensión local](comprension-local.md) no justificaban delegarles la comprobación de afirmaciones.

## Evaluación

Se guardó una copia del motor al comienzo de la tarea. Se excluyeron enlaces y títulos normalizados ya presentes en el archivo de prueba y en la investigación anterior. Esto no descarta que dos medios hayan contado el mismo hecho. El conjunto de desarrollo incluyó 52 notas de Cloudflare, JetBrains y Mozilla.

| Muestra | Entradas | Con extracto evaluable | Superan el filtro de noticias | Titulares distintos | Extractos con cambios de contenido | Solo espacios en extracto |
|---|---:|---:|---:|---:|---:|---:|
| Primera | 202 | 99 | 38 | 3 | 7 | 20 |
| Confirmación | 122 | 113 | 13 | 0 | 7 | 17 |

En la primera muestra se consultaron AWS, Microsoft DevBlogs, Docker, GitHub Engineering, OMG Ubuntu, Google Research y GeekWire. De las 103 entradas sin extracto, 99 eran etiquetas temáticas de Google Research. La segunda muestra incluyó Microsoft Research, MacRumors, Netflix, Kubernetes, Raspberry Pi, Shopify, Slack, TechCrunch Startups, Wired y WordPress. Se limitaron las entradas al período del 15 de septiembre al 14 de diciembre, hasta 25 por canal. La unidad fue una publicación, no una historia deduplicada por evento.

Ambas comparaciones usaron titulares y cuerpos reales de RSS o Atom, hasta 6.000 caracteres por entrada. Se registraron los canales solo en el adaptador de prueba. El filtro se midió por separado mediante la revisión editorial. Para comparar la redacción también fuera de los temas habituales, el adaptador omitió la comprobación de tema al seleccionar el pasaje. No se simuló una portada con esas notas. Se verificó la presencia de cada pasaje de evidencia en el título o texto de origen. Los conteos de cambios son diferencias de salida, no calificaciones de calidad.

La primera pasada de confirmación modificó 11 extractos más allá del espaciado y agregó tres límites. La revisión encontró introducciones que desplazaban contenido útil y opiniones tratadas como restricciones. Tras endurecer la conservación de contexto se repitió la prueba sobre las mismas entradas. La tabla muestra la repetición, no una nueva validación ciega. De las 13 notas que superaron el filtro en esta muestra, tres cambiaron y solo una cambió de contenido. La revisión fue del asistente, sin segundo evaluador. No se midió satisfacción humana.

En la edición real de las 14:27 se conservaron las diez claves, posiciones, titulares y extractos de la versión inicial. El perfil de prueba fue una copia temporal. Las regresiones sintéticas se ejecutan con `.venv/bin/python -m unittest tests.test_extract tests.test_news_english`. Los RSS son dinámicos. No se guardan bases ni cachés en el repositorio.

## Contexto de los extractos · 15 de diciembre de 2026

Se comparó una copia del motor local anterior al cambio con la revisión de contexto. Ambas incluyen los ajustes locales de portada posteriores a 4.0. La edición en inglés puede recuperar la frase que identifica al protagonista o añadir un detalle si la primera frase repite el titular. El pasaje ampliado debe ser continuo, estar en el original y medir como máximo 320 caracteres. Se descartan, entre otros casos, encabezados de crédito y cifras sin conexión suficiente con el asunto. El control posterior de salvedades sigue activo. Los límites y la coincidencia léxica son heurísticas. Una coincidencia de palabras no demuestra que dos frases hablen del mismo sujeto.

Se utilizaron artículos de RSS y Atom publicados entre el 15 de septiembre y el 15 de diciembre de 2026, hasta 25 por canal. Se eliminaron enlaces o títulos normalizados repetidos en el perfil y las tandas anteriores. Dos publicaciones sobre el mismo hecho pueden permanecer. Se procesaron hasta 6.000 caracteres limpios de cada cuerpo. El adaptador temporal registró cada canal externo como fuente de noticias en inglés para evaluar la redacción, sin activarlo en la aplicación. Se exigió un pasaje literal seleccionado por `discovery.lead`. Se comparó `discovery.brief` para ambos motores y se contó aparte la aceptación de `discovery.excerpt`. Esta última no mide la inclusión en portada.

| Tanda | Comparables | Admitidos por el filtro | Extractos distintos | Distintos entre admitidos |
|---|---:|---:|---:|---:|
| Desarrollo | 80 | 9 | 5 | 0 |
| Revisión 1 | 212 | 15 | 7 | 1 |
| Revisión 2 | 304 | 53 | 3 | 0 |
| Revisión 3 | 441 | 99 | 10 | 2 |
| Confirmación independiente | 462 | 58 | 13 | 1 |

Las tres revisiones intermedias sirvieron para corregir errores, entre ellos unir una línea de crédito o una cifra promocional al extracto. La tabla informa las repeticiones con el motor final. La confirmación usó 33 canales con pasajes comparables. De 487 entradas, 486 eran únicas y 24 de estas carecían de pasaje evaluable. No se modificó el motor al ver sus resultados. En las 462 comparaciones se mantuvieron los titulares y los límites y se encontró cada evidencia en el cuerpo o título. Esto mide trazabilidad, no veracidad. Los 13 cambios incluyen casos poco útiles, entre ellos una introducción redundante sobre una versión de software. No se midió satisfacción de lectores ni se hizo una evaluación ciega de preferencias.

En una copia del perfil actualizado a las 12:24, CADground pasó el filtro de aportes de la comunidad al recuperar la descripción de lo que permite hacer. La portada mantuvo seis historias, con dos del día en lugar de una. La selección puede cambiar porque ese filtro lee el extracto. Se conservaron votos y pesos. Las pruebas sintéticas de regresión se encuentran en `tests/test_extract.py`. Las instantáneas de feeds y del perfil quedan fuera del repositorio.
