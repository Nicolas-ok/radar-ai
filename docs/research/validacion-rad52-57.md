# RAD-52 a RAD-57 · Qué recupera la versión 4.7.0

**Resultado editorial.** Ocho de las 16 prioridades conocidas llegaron a portada. No entró ninguno de los 43 casos de reserva. En seis fechas independientes la selección fue idéntica a 4.6.0. La mejora se comprobó en los casos de desarrollo y sigue sin demostrarse fuera de ellos.

## Qué cambió

El [lector de experimentos](../../radar/experiment.py) trabaja con oraciones completas de la fuente y pasa por la comprobación de cifras del motor común. RAD-52 diferencia medidas en simulación de efectos proyectados. RAD-53 mantiene cada tarea y configuración junto a su referencia. RAD-54 identifica la etapa medida. RAD-55 conserva condiciones adversas explícitas. RAD-56 usa la tarea para crear el titular. Las [regresiones originales](../../tests/test_experiment.py) incluyen cifras inválidas, proyecciones, negaciones y pérdida de ventajas. El alcance se limita a construcciones reconocidas en inglés con lecturas en español e inglés.

No se alteraron puntajes, cupos, diversidad, preferencias ni fuentes del producto. Los perfiles de prueba son temporales. Los controles quedan fuera del motor.

## Casos conocidos

Los [59 estudios ya revisados](omisiones-59-rad49.md) sirvieron para desarrollar las reglas. Las fichas completas pasaron de 5 a 10. Además de cinco fichas nuevas, tres que ya tenían texto superaron la barrera del titular con una lectura más precisa. En español se pasó de cero a ocho investigaciones. En bilingüe se conservaron las tres noticias y se incorporaron las mismas ocho investigaciones. No hubo desplazamientos ni duplicados detectados por similitud de títulos.

| Fecha de 2026 | Alta | Comprobación contra el resumen original |
|---|---|---|
| 9 abril | [TrACE](https://arxiv.org/abs/2604.08369v1) | Mantiene dos presupuestos y dos tareas. Las reducciones de llamadas son del 33 % y 39 % para una configuración y del 55 % y 65 % para la otra. |
| 9 abril | [ExecTune](https://arxiv.org/abs/2604.09741v1) | Hasta 9,2 % de mejora en exactitud y hasta 22,4 % de reducción de costo. Los máximos pueden corresponder a pruebas diferentes. |
| 16 abril | [Nautilus](https://arxiv.org/abs/2604.14825v1) | Separa los máximos del 23 % y 42 % según el equipo. |
| 23 abril | [Tool Attention](https://arxiv.org/abs/2604.21816v1) | El 95 % corresponde a tokens de herramientas por turno en simulación. No atribuye ese ahorro a dinero o latencia reales. |
| 23 abril | [Flujos científicos](https://arxiv.org/abs/2604.21910v1) | Del 44 % al 83 % en coincidencia exacta de intención. La ficha no atribuye el resultado a todo el flujo. |
| 7 mayo | [Control adaptativo](https://arxiv.org/abs/2605.06877v1) | Reducciones de 12 y 19 puntos en dos regímenes. La ventaja desaparece con memoria larga y hubo fallos de entrenamiento. |
| 14 mayo | [Automatización periódica](https://arxiv.org/abs/2605.14237v1) | El intervalo del 93,3 % al 99,98 % mide ahorro mensual de tokens en tareas periódicas. |
| 14 mayo | [Pruebas web](https://arxiv.org/abs/2605.15281v1) | El 55 % y el 93 % corresponden al éxito al generar scripts. La ejecución correcta requiere otra medición. |

Las ocho prioridades restantes se repartieron entre cuatro comparaciones inciertas, dos titulares sin contexto suficiente, una ficha incompleta y una cita admitida en bilingüe que quedó por debajo del mínimo. La simulación previa de doce altas suponía fichas admisibles. La selección real exige evidencia que el lector pueda interpretar.

## RAD-57 · Fechas independientes

Se reservaron seis cortes anteriores a los de desarrollo. Cada reconstrucción cubre 72 horas hasta las 23:59 UTC, con artículos reales de la API de arXiv (cs.AI, cs.RO y cs.LG, hasta 500 resultados por consulta) y noticias fechadas del archivo local. Se conservaron primeras versiones con resumen. Se excluyeron 28 registros del 26 de febrero por discrepancia entre mes de identificador y publicación. El control por identificador, título normalizado y resumen largo no encontró solapamientos de arXiv con los cortes de referencia revisados. La cobertura histórica de los canales es parcial.

| Corte de 2026 | Publicaciones | Estudios elegibles | Fichas completas | Portada ES | Portada bilingüe |
|---|---:|---:|---:|---:|---:|
| 26 febrero | 259 | 8 | 0 | 0 | 1 |
| 5 marzo | 318 | 9 | 1 | 0 | 1 |
| 12 marzo | 282 | 13 | 0 | 0 | 1 |
| 19 marzo | 293 | 12 | 0 | 0 | 1 |
| 26 marzo | 305 | 14 | 1 | 0 | 0 |
| 2 abril | 300 | 17 | 1 | 0 | 0 |
| **Total** | **1.757** | **73** | **3** | **0** | **4** |

Los valores coinciden en ambas versiones. La portada bilingüe conservó dos noticias y las investigaciones [del 5 de marzo](https://arxiv.org/abs/2603.04549v1) y [del 12 de marzo](https://arxiv.org/abs/2603.12396v1). No hubo altas, bajas ni duplicados nuevos. La precisión de nuevas incorporaciones independientes sigue siendo desconocida.

En bilingüe quedaron 53 comparaciones inciertas, 14 fichas incompletas, dos sin titular contextual y dos que superaron esos filtros sin llegar a portada. Se conservaron los 76 fragmentos detectados en las fichas de ambos idiomas. La fidelidad literal de las citas no prueba que se hayan interpretado todos los hallazgos.

## Cierre de la optimización P0

Se cierra la recuperación de investigaciones como línea de optimización. P1 sigue en pausa. Una edición breve es válida aunque no incluya estudios. Una omisión concreta que afecte una decisión del lector puede justificar una corrección. El número de artículos descartados por sí solo no la justifica.

La revisión unificó el formato decimal y la construcción de fichas con evidencia, y simplificó el orden de evaluación. Se conservaron los controles de fidelidad, el historial, los votos locales y las opciones de lectura y exportación. Retirar funciones por su tamaño carece de respaldo en datos de uso.

Se compararon 18 reconstrucciones históricas antes y después de simplificar. Coincidieron las fichas en español e inglés de 207 candidatos semanales, entre ellos 196 investigaciones elegibles, y las selecciones ordenadas en español, inglés y bilingüe. En la demo ficticia coincidieron Markdown y el contenido de JSON salvo la hora generada en cada ejecución. Esto verifica equivalencia en la muestra, sin medir uso real ni satisfacción.

## Repetición

Ejecutar cada versión por separado sobre copias en memoria de las mismas capturas sin personalización. En cada copia usar `db.ingest([], now)` antes de [snapshot y compare](../../tests/audit_recovery.py). Comparar candidatos, elegibilidad, fichas completas, altas y bajas por identificador en español, inglés y bilingüe. Comprobar los fragmentos con [el auditor de preservación](../../tests/audit_preservation.py). El archivo de [etiquetas editoriales](../../tests/controls_omissions49.csv) corresponde solo al desarrollo. Las bases y cachés quedan fuera de Git.
