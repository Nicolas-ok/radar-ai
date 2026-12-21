# RAD-46 a RAD-49 · Comparaciones con contexto

**Resultado.** La versión 4.6.0 recuperó cinco de las [14 omisiones conocidas](omisiones-14-prioritarias.md) en castellano. En seis cortes independientes no cambió la selección. Estos resultados todavía no demuestran una mejora general de la recuperación.

## Qué cambió

El [lector de comparaciones](../../radar/joint.py) reconoce relaciones expresadas en una misma oración original. RAD-46 conserva métricas emparejadas y separa simulación de pruebas físicas. RAD-47 vincula cada cifra con su referencia. RAD-48 mantiene la variante adversa cuando puede interpretarla y descarta lecturas conjuntas ante señales de contradicción. RAD-49 usa la tarea identificada en el título o la cita para contextualizar el titular. Las fichas pasan por la verificación de evidencia y los filtros existentes. Siguen vigentes los mismos umbrales y la misma penalización por tema.

Las [regresiones](../../tests/test_joint.py) incluyen comparaciones con cifras inventadas, negaciones, referencias distintas, resultados adversos y límites inválidos. Las reglas tienen cobertura lingüística limitada y no interpretan libremente cualquier resumen científico.

## Casos de desarrollo

En los seis archivos de mayo y junio con 64 investigaciones elegibles, las fichas completas pasaron de 3 a 8. Se revisaron las cinco altas contra los resúmenes originales.

| Fecha de 2026 | Nueva investigación | Qué conserva la lectura |
|---|---|---|
| 21 mayo | [Pruebas de software](https://arxiv.org/abs/2605.22175v1) | Detección media del 71,04 % al 39,81 % al cambiar las mutaciones. Evita inferir menos defectos. |
| 28 mayo | [Verificación de afirmaciones](https://arxiv.org/abs/2605.29712v1) | Ahorro superior al 80 % frente al razonamiento sin guía. La comparación de calidad corresponde a otras alternativas. |
| 4 junio | [Herramientas de agentes](https://arxiv.org/abs/2606.06284v1) | Una herramienta por paso frente a 100, ahorro cercano al 90 % frente al menú completo y éxito comparable al mejor método causal. |
| 11 junio | [Navegación](https://arxiv.org/abs/2606.12550v1) | Éxito medio un 37 % mayor y un 52 % menos de intervenciones por misión. |
| 25 junio | [Criterio de parada](https://arxiv.org/abs/2606.27009v1) | Ahorro del 38 % de tokens operativos en 60 preguntas. El costo de evaluar cada ronda hizo contraproducente la otra variante. |

En inglés y en bilingüe, la última incorporación desplazó a [COOPA](https://arxiv.org/abs/2606.27611v1) por diversidad temática. Son hallazgos distintos. En castellano no hubo bajas. El [trabajo de manipulación bimanual](https://arxiv.org/abs/2605.21710v1) ya presenta ambos entornos con un titular contextual, pero no entró en portada. Ninguno de los 16 controles de reserva se incorporó.

## Validación independiente

Se procesaron los mismos datos en dos ejecuciones separadas del motor 4.5.0 y 4.6.0, con perfiles temporales sin personalización, sin inferencia y con las bases copiadas a memoria. Se compararon candidatos, elegibilidad, fichas completas e identificadores de portada por idioma con [audit_recovery](../../tests/audit_recovery.py). Para repetir, generar el JSON de referencia con el código anterior y pasar ese JSON mediante `--before` al ejecutar el auditor con el nuevo lector sobre la misma captura. Las bases no se guardan en Git.

Reconstrucciones parciales de 72 horas hasta las 23:59 UTC con la API pública de arXiv, categorías cs.AI, cs.RO y cs.LG, hasta 500 resultados por consulta, primeras versiones fechadas con resumen y otras publicaciones del archivo local. Se excluyeron 70 resultados del 30 de abril por discrepancia entre mes de identificador y publicación. No se detectó solapamiento de los artículos de arXiv retenidos por identificador, título normalizado o resumen largo con los cortes anteriores revisados.

| Corte 2026 | Publicaciones | Estudios elegibles | Fichas completas | Portada ES | Portada bilingüe |
|---|---:|---:|---:|---:|---:|
| 9 abril | 298 | 13 | 1 | 0 | 0 |
| 16 abril | 314 | 12 | 1 | 0 | 1 |
| 23 abril | 328 | 11 | 2 | 0 | 2 |
| 30 abril | 252 | 6 | 0 | 0 | 0 |
| 7 mayo | 280 | 9 | 0 | 0 | 0 |
| 14 mayo | 310 | 8 | 1 | 0 | 0 |
| Total | 1.782 | 59 | 5 | 0 | 3 |

Las dos versiones dieron los mismos resultados en esta tabla. Las tres tarjetas bilingües fueron noticias. No hubo altas, desplazamientos ni duplicados nuevos. Sin incorporaciones independientes, su precisión es desconocida. La muestra contiene 63 fragmentos de resultado y carece de etiquetas independientes de utilidad para estimar la recuperación total.

Dos omisiones ilustran los límites actuales. [TrACE](https://arxiv.org/abs/2604.08369v1) compara llamadas ahorradas con exactitud similar en dos tareas y dos configuraciones. [ATI](https://arxiv.org/abs/2604.13959v1) combina una transición de exactitud con una reducción relativa de llamadas remotas. En ambos casos conviene representar cada métrica, tarea y referencia por separado antes de intentar resumirlas. Reservar fechas nuevas para validar cualquier ajuste futuro. Mantener P1 en pausa.
