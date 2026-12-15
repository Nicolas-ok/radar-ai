[Auditoría 3.1 · las 53 candidatas y la comparación independiente](cobertura-3.1.md)

# Auditoría editorial 3.0 · 14 de diciembre de 2026

El filtro diario y el semanal requieren una ficha con título, hallazgo, contexto, uso, límite y un pasaje del resumen en ambas lenguas. El motor separa la detección de un candidato de su publicación. Si la comparación no se puede contar de forma fiable, el original queda en el archivo. Las revisiones de portada conservan la selección anterior en `edition_history` y las decisiones históricas en `decisions`. Solo se compactan los lugares de la fecha editorial actual. Se mantienen visibles los avisos de retiro.

## Comparación independiente con 2.9

Se congeló el código anterior y se reprodujeron respuestas Atom públicas de arXiv en bases temporales vacías, sin votos ni modelos. Se usó la primera página de hasta 500 resultados por categoría ordenada por envío descendente. Se agruparon las entradas por identificador y se excluyeron versiones con fecha posterior al corte. La primera ventana corresponde a cs.LG del 2 al 8 de febrero de 2026. La segunda abarca cs.AI, cs.CL, cs.CV, cs.LG y cs.RO del 7 al 13 de septiembre de 2026. Cortes a las 00 UTC del día siguiente. Son ventanas diferentes de las de la evaluación 2.9.

| Muestra | Trabajos | Candidatos diarios o semanales 2.9 → 3.0 | Diarios que pasan el filtro 2.9 → 3.0 | Semanales completos 2.9 → 3.0 |
|---|---:|---:|---:|---:|
| Febrero | 500 | 6 → 6 | 0 → 0 | 0 → 0 |
| Septiembre | 1.887 | 50 → 50 | 5 → 1 | 2 → 2 |

Se compararon los mismos identificadores antes de aplicar el cupo. En septiembre salieron del filtro diario cuatro fichas incompletas. Se conservaron las tres fichas completas de [robótica](https://arxiv.org/abs/2609.09941), [evaluación](https://arxiv.org/abs/2609.12533) y [procesamiento de voz](https://arxiv.org/abs/2609.09719). Ninguna pérdida se debió al límite de diez. La muestra mide cobertura y completitud estructural. Faltan etiquetas humanas independientes para estimar precisión y recuperación científica. La detección de contrastes se limita a relaciones y formulaciones reconocibles en los resúmenes.

## Reproducción del incidente

La edición guardada del 14 de diciembre a las 05:08 se usó como diagnóstico, por separado. La supuesta réplica pasó a seguimiento. Una comparación vinculó tiempo y precisión al mismo modelo de referencia. Otra conservó el contraste entre la prueba reutilizada y la independiente. Las pruebas de archivo y paginación usan ahora resultados sintéticos completos para ocupar lugares. Los originales siguen en las pruebas editoriales. Una revisión positiva del modelo opcional por sí sola ya no habilita una ficha incompleta. El modelo se sustituyó por un doble en esas pruebas.

# Auditoría editorial 2.9

Se reprodujeron nueve semanas en un perfil temporal sin votos ni inferencia. El transporte se sustituyó por respuestas Atom reales. Se comparó por identificador de trabajo, con las mismas fechas y fuentes en las dos versiones. Se congeló la copia de 2.8 antes de editar. Cada semana se evaluó por separado, sin consumir los lugares de un usuario.

| Semanas de envío | Trabajos | Aptos 2.8 → 2.9 | Fichas completas 2.8 → 2.9 |
|---|---:|---:|---:|
| 6, 13 y 20 de abril de 2026 | 1637 | 75 → 54 | 3 → 3 |
| 3, 10 y 17 de agosto de 2026 | 1921 | 66 → 50 | 6 → 5 |
| 6, 13 y 20 de enero de 2025, muestra nueva | 1013 | 28 → 20 | 1 → 0 |

Todas las fichas completas entraron en la reserva de las corridas. El filtro más estricto redujo la cobertura. El [caso de agosto](https://arxiv.org/abs/2608.15004) y el [caso de enero](https://arxiv.org/abs/2501.05991) dan niveles de desempeño, pero los pasajes elegidos no cuantifican la ventaja frente al método de referencia. El control histórico de abril permitió corregir un problema de lectura de diferencias escritas entre delimitadores matemáticos. No hay anotación humana independiente del universo, ni estimación de sensibilidad o precisión global.

## Especialización editorial

Se desactivaron temporalmente las ramas de aplicación, explicación contextual y frenada de 2.8. Se mantuvieron las 3 y 6 fichas de los controles históricos. En enero la comparación de 2.9 con y sin esas ramas dio cero fichas en ambas. Esto no demuestra que sean innecesarias en otras ediciones. En la edición del usuario del 13 de diciembre varias noticias dependen de ellas. Se conservaron para no perder explicaciones, y la auditoría identifica las fichas especializadas con `specific`.

Los grupos incluyen instrucciones, video, rompecabezas, células, pose, densidad de personas, dibujos, reconocimiento de nombres y predicción de texto en `_application`. En `_domain_context` se agrupan la frenada y las aplicaciones de `_explain`, como acero, robótica y consultas de datos. La ablación conserva las reglas generales de cantidades, sujetos y métricas. No debe interpretarse como la eliminación de todo vocabulario especializado.

## Repetir una semana

La primera captura contiene cs.AI, cs.LG y cs.RO. La segunda contiene cs.CV, cs.CL, cs.SY, cs.HC, physics.app-ph, cond-mat.mtrl-sci y q-bio.QM. En cada consulta de arXiv se combinan categorías con OR y el intervalo de envío con AND. Seleccionar desde las 00:00 UTC del primer día hasta las 23:59 del séptimo, orden descendente por submittedDate, hasta 500 resultados por captura. El corte está once días después del inicio. Solo se cuentan primeras versiones que superan el control de antigüedad de la reserva.

```sh
python -m tests.audit_week 2025-01-17T00:00:00Z ia.atom aplicaciones.atom > semana.jsonl
python -m tests.audit_week 2025-01-17T00:00:00Z ia.atom aplicaciones.atom --general-only > general.jsonl
python -m tests.report_audit semana.jsonl
python -m tests.report_audit general.jsonl
```

El informe admite varias semanas de una misma versión y rechaza IDs repetidos. Mantener los archivos locales fuera de Git. Una consulta futura puede devolver versiones nuevas y cambiar las cifras. No se incluyen capturas privadas en el repositorio. La muestra de enero se considera histórica desde esta revisión.

## Próximo control ciego

Antes de otro ajuste reservar un período sin solapamientos con los anteriores y un conjunto de etiquetas administrado fuera del proyecto por un evaluador independiente. Congelar archivos, huellas, cortes y versión antes de ver predicciones. Anotar por separado tarea, referencia, cifra, unidad, modalidad y pasaje. Distinguir error de evidencia, abstención, fallo editorial y exclusión por cupo. Las pruebas públicas con datos sintéticos son regresiones y no sustituyen ese control.
