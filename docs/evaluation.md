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
