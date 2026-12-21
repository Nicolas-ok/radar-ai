# Por qué no llegó ninguna investigación a portada

Revisión de la [edición del 18 de diciembre](validacion-correctiva-2026-12-18.md) a las 10.10 de Buenos Aires. Se usó la copia temporal del corte de las 10.03, con 4.756 publicaciones, sin votos ni inferencia. Se revisaron los pasajes locales y, cuando faltaba contexto, los resúmenes disponibles. Las cifras son declaraciones de los autores. No se replicaron experimentos ni se evaluaron los textos completos.

## Diagnóstico

De 30 estudios elegibles de la semana, 24 eran del día. El [control de ficha](../../radar/castellano.py) exige una explicación respaldada en ambos idiomas. En los dos idiomas coincidió el diagnóstico de cada estudio. Hubo 25 fichas inciertas y cuatro sin contexto, uso ni limitación. La vía de cita breve tampoco rescató esas 29. El único estudio que llegó al puntaje en modo bilingüe quedó debajo del mínimo semanal. Ninguno quedó fuera por cupo.

## Prueba de sensibilidad

Repetí la [selección bilingüe](../../radar/explore.py) en memoria. En cada ensayo simulé que un único estudio rechazado superaba la función publishable. Conservé el pasaje, las demás comprobaciones, el orden, las penalizaciones, los umbrales de 50 para hoy y 55 para la semana y el máximo de diez. La columna «Entra solo» indica si apareció al cambiar ese único control. Es una simulación de selección, no una validación del texto de la ficha.

De las 29 omisiones, 12 entrarían por separado. Si se deja pasar a las 29 juntas, entran seis estudios y quedan cuatro noticias de las cinco originales. Dar paso solo a AutoDP, simulación de usuarios y voz en dispositivo produce ocho historias y mantiene las cinco originales. RAC-Nav por sí sola desplaza la nota sobre el humanoide de Siemens aun sin agotar el cupo. El ranking penaliza temas repetidos. Conviene comparar la utilidad de ambas antes de decidir qué conservar.

## Registro por hallazgo

«Incompleta» indica que faltaron los tres campos indicados arriba. «Incierta» describe la ficha generada, no la calidad científica del estudio. Cada enlace corresponde al original registrado en la captura.

| Estudio e ID | Freno real | Entra solo | Juicio editorial |
|---|---|---|---|
| [Sepsis multimodal](https://doi.org/10.1038/s41598-026-81766-6) · 4b4db | Puntaje | Ya pasó | La cita mide latencia del codificador. No demuestra beneficio clínico. Puntaje final 45,85 sobre 55 requeridos. |
| [PLD-Tooth](https://arxiv.org/abs/2612.28237) · a0297 | Incompleta | Sí | Reconstrucción dental. El pasaje describe el método y el resumen no cuantifica la ventaja frente a alternativas. |
| [Ajuste eficiente para código](https://doi.org/10.1145/3806390) · 9e2a2 | Incompleta | No | La comparación de memoria y detección de defectos está fuera del pasaje elegido. Revisar extracción antes de resumir. |
| [EnzymeForge](https://arxiv.org/abs/2612.28687) · 21413 | Incompleta | Sí | Mejora en un nivel de clasificación, sin ventaja clara en el otro. Interés especializado. |
| [LAM-MathDiag](https://arxiv.org/abs/2612.28730) · 77965 | Incompleta | Sí | El pasaje explica el entrenamiento. La clasificación cambia según el juez. Evitar un titular de liderazgo. |
| [HyperBeam](https://arxiv.org/abs/2612.29033) · e9153 | Incierta | No | Distinguir precisión top-1 y top-5. El rango de latencia mezcla plataformas. |
| [DARC](https://arxiv.org/abs/2612.29444) · efb1f | Incierta | No | Prometedor para modelos de video locales. Separar energía en un dispositivo del máximo en cinco GPU. |
| [AutoDP](https://arxiv.org/abs/2612.27689) · a76cb | Incierta | Sí | **Probar.** Frente al despliegue manual, hasta 79,3 % menos tiempo de despliegue. La reducción de latencia de inferencia supera el 26,6 % en promedio. No mezclar ambas medidas. |
| [JRP-Mix](https://arxiv.org/abs/2612.27721v1) · a72c7 | Incierta | No | La comparación depende de la relación señal-ruido. Difícil interpretar el error sin esos parámetros. |
| [WSP](https://arxiv.org/abs/2612.28354) · 437e5 | Incierta | Sí | Estudio exploratorio con diez ventanas por clase. El beneficio cambia mucho según la inicialización de referencia. |
| [codeTLM](https://arxiv.org/abs/2612.29391) · a99ee | Incierta | Sí | Revisar. Soluciones no copiadas y aciertos verificados por segundo de GPU miden cosas distintas. La proyección a mayor escala no se ensayó. |
| [Control de activaciones](https://arxiv.org/abs/2612.27282) · 4810f | Incierta | No | Interesa la fiabilidad en ocho muestras consecutivas. Separar las dos tareas antes de publicar. |
| [Segmentación vial](https://arxiv.org/abs/2612.28637) · f027e | Incierta | No | Menos operaciones y más cuadros por segundo son máximos diferentes. Conservar conjunto y GPU. |
| [Negociación con agentes](https://arxiv.org/abs/2612.29325v1) · 21455 | Incierta | No | Revisar el efecto de la duración de la conversación. Hace falta contexto del escenario para interpretar el riesgo. |
| [Simulación de usuarios](https://arxiv.org/abs/2612.27857) · 1c662 | Incierta | Sí | **Probar.** Un simulador rindió bien cuatro meses después en el mismo producto. En otros dos tuvo errores de unas 16 y 1,8 veces los de sus respectivas referencias. Validar antes de transferir. |
| [TEA](https://arxiv.org/abs/2612.28023) · cd9ca | Incierta | No | Mejora en segmentación. El pasaje no aclara si la diferencia en mIoU corresponde a puntos o a un cambio relativo. |
| [Anclaje numérico visual](https://arxiv.org/abs/2612.28088) · cd90a | Incierta | Sí | Revisar. Seis modelos en el diagnóstico, uno en la intervención. No extender la mejora a los seis. |
| [Manipulación con audio](https://arxiv.org/abs/2612.28126) · b3ec4 | Incierta | No | Útil para robótica. Cinco tareas con contacto oculto. Separar éxito y progreso frente a las dos referencias. |
| [QMMR](https://arxiv.org/abs/2612.28510) · 4c367 | Incierta | Sí | Revisar. Menos redundancia en seis conjuntos a costa de BERTScore. No equiparar menor repetición con mayor fidelidad. |
| [Marcas de agua](https://arxiv.org/abs/2612.28797) · 2d159 | Incierta | No | La resistencia a paráfrasis varía según conjunto. No confundir puntos porcentuales con porcentaje relativo. |
| [WellLog](https://arxiv.org/abs/2612.29327) · e1949 | Incierta | No | Comparación especializada en pozos. Menos parámetros no acredita menor costo de ejecución. |
| [DA-PHNO](https://arxiv.org/abs/2612.28078) · f4044 | Incierta | No | Los errores de posición y velocidad varían entre dos conjuntos. Falta la referencia en la frase seleccionada. |
| [SCAMBRIDGE](https://arxiv.org/abs/2612.26774v1) · c58b6 | Incierta | No | Revisar por ejecución local. Distinguir tamaño, velocidad y aprendizaje humano. Verificar dispositivo y referencia. |
| [BRIDGE-CH4](https://arxiv.org/abs/2612.27610) · 4d4c7 | Incierta | No | Métricas de extrapolación de metano. Mantener separados el error temporal y el ajuste espacial. |
| [SmartInvest](https://arxiv.org/abs/2612.28321) · 48099 | Incierta | Sí | Recuperación entre cien empresas. La métrica no mide rendimiento de inversión. Baja prioridad general. |
| [RAC-Nav](https://arxiv.org/abs/2612.28726) · c023e | Incierta | Sí | **Revisar aparte.** Con ejecución bloqueante, el éxito seguro cayó del 17,2 % con simulación pausada al 6,3 % en tiempo real. La cifra no mide pruebas físicas. |
| [Metamorphysics](https://arxiv.org/abs/2612.29337) · 9aac3 | Incierta | No | Menor tiempo de entrenamiento en dos robots con una sola semilla. Falta evidencia de estabilidad. |
| [Voz en dispositivo](https://arxiv.org/abs/2612.27663) · dcbf4 | Incierta | Sí | **Probar.** Con listas de mil entradas, 10 % menos error de palabras frente al sistema sin sesgo contextual en seis conjuntos públicos. El 46 % corresponde a pruebas privadas. |
| [PanoViT](https://arxiv.org/abs/2612.27824) · 3dbcd | Incierta | No | Menos parches no demuestra menor latencia real. Pedir mediciones antes de afirmar aceleración. |
| [AutoGGO](https://arxiv.org/abs/2612.27881v1) · 2a387 | Incierta | No | Mejor rendimiento en cinco de seis mapas. El máximo no describe todos los almacenes. |

## Siguiente prueba P0

Usar los tres casos marcados para probar una ficha que indique qué cambió, frente a qué, en qué condiciones y dónde deja de valer. Exigir evidencia textual para cada cifra y mantener separadas las referencias. Si faltan esos datos, conservar el descarte. Probar con ejemplos originales y validar después en fechas independientes, incluyendo negativos, duplicados y noticias desplazadas. No usar estos IDs como excepciones del motor. Esta muestra sirvió para elegir los casos y no permite estimar precisión futura.
