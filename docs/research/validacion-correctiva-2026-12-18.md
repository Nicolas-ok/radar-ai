# RAD-24 a RAD-29 · Validación del 18 de diciembre

Comparé el motor anterior y el corregido sobre una copia de la misma captura de las 10.03 de Buenos Aires. Usé perfiles temporales, sin votos ni inferencia, y fijé la lectura a las 10.10. Repetí la lectura sobre otra sincronización de las 10.04. Las dos consultas recibieron datos de 23 de 23 fuentes, con 11 avisos, incluidos originales incompletos y entradas omitidas. Cada archivo contenía 4.756 publicaciones. El [informe del 17](validacion-real-2026-12-17.md) aporta casos de referencia. Su base temporal ya no estaba disponible.

| Indicador | Anterior | Corregido | Segunda captura |
|---|---:|---:|---:|
| Cambios visibles en el archivo | 13 | 0 | 0 |
| Portada ES | 0 | 0 | 0 |
| Portada EN | 5 | 5 | 5 |
| Portada bilingüe opcional | — | 5 | 5 |
| Estudios en portada | 0 | 0 | 0 |

Los cinco hallazgos fueron los mismos. Al revisar los diez pares no encontré eventos repetidos. Las dos notas de NVIDIA cubren distribución de habilidades mediante OCI y trazabilidad de agentes en simulación. Las otras tres cubren aplicaciones móviles, hallazgos de calidad de código en GitHub y pruebas de un robot humanoide. Esto no mide duplicados fuera de portada.

## Qué cambió

- Las diferencias de acentos y símbolos entre LaTeX y Unicode dejaron de generar avisos. Se conserva el original. Las pruebas con datos sintéticos cubren además signos y unidades. No apareció una revisión sustantiva para medir su detección en vivo.
- En [RoboDeploy-0](https://www.xataka.com/robotica-e-ia/robots-ia-parecen-cada-vez-capaces-prueba-20-modelos-revela-que-incluso-mejor-falla-mitad-veces), la ficha recuperó el 48 % en pruebas físicas y la descripción de la evaluación mixta con 20 modelos. El hallazgo quedó fuera por puntaje. La distinción entre adaptación y ejecución se probó con un ejemplo sintético. EgoTrack no apareció en esta captura.
- La opción bilingüe permite leer los cinco originales ingleses desde la interfaz en castellano. No hubo traducción automática ni cambios de idioma por defecto.

## Dónde se perdieron candidatos

En la selección bilingüe hubo 58 noticias y 30 estudios elegibles en la semana. De las noticias, 22 de comunidad quedaron fuera por el control de respaldo, 31 por puntaje y cinco entraron. De los estudios, 29 no pasaron el filtro de ficha y uno llegó a puntuación por una cita comparativa sobre latencia de inferencia. Quedó bajo el umbral. Ninguna exclusión se debió al cupo de diez.

La precisión de las fichas mejoró en casos concretos. La cobertura de portada sigue pendiente. Conviene revisar con etiquetas independientes las omisiones de varias fechas antes de bajar umbrales o ampliar las plantillas. Las dos capturas están separadas por un minuto y no permiten estimar recuperación global.
