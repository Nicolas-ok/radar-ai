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
