# Revisión de arquitectura de evidencia · RADAR 4.4.0

**Recomendación.** Mantener P1 en pausa. Antes de aceptar más fichas, separar la comprobación del hallazgo de la redacción. El primer objetivo es que una cifra conserve su significado en portada, semana, detalle y exportación. Después conviene evaluar la utilidad de ordenar los hallazgos ya comprobados.

## Un error que la portada oculta

El [estudio de cosecha robótica](https://arxiv.org/abs/2607.13799v1) comunica un rango de tasas de éxito de 71,7 % a 88,3 % y un costo adicional de 1,22 segundos de media. En el corte del 16 de julio, la ficha base de semana dice que la tasa **pasó** del primer valor al segundo. La salida de lectura redondea a 72 % y 88 %. La misma transformación ocurre en inglés. El original no atribuye esos extremos a un antes y un después. La portada lo descarta por ficha incompleta, pero semana puede mostrarlo.

Se reproduce con dos oraciones inventadas. [La función de lectura de métricas](../../radar/castellano.py#L305) produce el mismo cambio para ambas. Identifica una métrica y dos valores con unidades compatibles y elige un verbo de transición sin distinguir la relación. El fallo precede al redondeo.

```python
from radar.castellano import _metric
from radar.i18n import using

with using("es"):
    print(_metric("The system achieved success rates ranging from 41% to 89% across tasks."))
    print(_metric("The success rate improved from 41% to 89% across tasks."))
```

La primera debe conservar un intervalo o abstenerse. Solo la segunda justifica una transición. Este informe registra el defecto. La revisión no modificó el motor.

## Qué hace el sistema actual

| Etapa | Decisión observada | Riesgo |
|---|---|---|
| [Ingreso y archivo](../../radar/archive.py#L275) | Preserva publicaciones, versiones e historial de decisiones. El control de fechas se aplica al ingresar. | La muestra etiquetada empieza después de la elegibilidad y no detecta pérdidas de ingreso. |
| [Evaluación científica](../../radar/editorial.py#L363) | Evalúa la frase con hasta dos anteriores y una posterior. Elige por puntaje y guarda un pasaje de hasta 480 caracteres. | La frase de referencia o una condición pueden quedar fuera de lo que recibe la redacción. Se conserva el original completo. |
| [Resultado de la decisión](../../radar/core.py) | Guarda texto, señales, motivos, estado, puntaje y primaria. | No queda una relación estructurada entre cada cifra, su referencia, unidad, población y condiciones. |
| [Composición](../../radar/castellano.py#L1002) | Intenta mediciones, contrastes, plantillas y recuperaciones en orden. [Finding](../../radar/plain.py) ya representa algunos resultados, pero no es la interfaz común. | Distintas vías vuelven a interpretar el texto y pueden asignar significados distintos. La primera respuesta puede impedir que se evalúe otra mejor. |
| [Admisión](../../radar/castellano.py#L824) | Para la ficha ordinaria exige campos completos en ambos idiomas y al menos una cita literal del cuerpo. Hay una vía de extracto para inglés o bilingüe. | Comprobar que una frase existe no valida cada afirmación. La disponibilidad de una traducción también condiciona la selección. |
| [Selección diaria](../../radar/archive.py#L649) y [semanal](../../radar/explore.py#L28) | El primer filtro afecta la lista inicial. La selección final vuelve a comprobar la ficha, exige titular en ciertas familias, suma tres puntos por pertenecer a la lista inicial y aplica diversidad y umbral. | Una intervención solo en el último filtro puede subestimar cuántos casos entrarían. |
| [Puntaje](../../radar/discovery.py#L177) | En investigación, calidad e impacto se derivan del mismo puntaje científico. Hasta 20 puntos dependen de términos de acción en título y pasaje. | Se pondera dos veces la misma señal. El vocabulario técnico de una tarea puede quedar fuera del indicador de utilidad. |
| [Lectura y exportación](../../radar/reader.py#L798) | Las listas fuera de Hoy pueden presentar fichas que no pasarían el filtro de portada. | Hay que verificar las afirmaciones antes de cualquier salida, aunque el usuario explore el archivo. |

## Medición por hallazgo

Se repitió el análisis sin red ni inferencia sobre los [50 controles](../../tests/controls_recovery41.csv) de [diez cortes históricos](validacion-rad36-41.md). Son 20 prioritarios y 30 reservados para revisión. Reservado no implica que algo sea falso o ruido. Los controles ya son conocidos, no una nueva validación independiente. Se usó la interfaz en español con originales bilingües, sin votos ni lugares fijados. Las 50 reevaluaciones coincidieron con el estado, puntaje y pasaje archivados.

| Indicador | Prioritarios (20) | Reservados (30) |
|---|---:|---:|
| Hallazgos candidatos antes de escoger el mejor | 21 | 32 |
| Pasaje cortado dentro de una oración | 5 | 6 |
| Ficha incierta | 18 | 24 |
| Ficha incompleta sin marca de incertidumbre | 1 | 5 |
| Ficha sin titular específico exigido | 1 | 0 |
| Superó el control de ficha y titular | 0 | 1 |
| En portada sin intervención | 0 | 0 |
| Entra al omitir la comprobación de ficha solo al final | 6 | 4 |
| Entra al omitirla también al ordenar la lista diaria | 6 | 6 |

Las últimas filas son ensayos separados, un hallazgo por vez. Se mantuvieron la exigencia de titular, puntaje, diversidad y cupo. No se generó ni aprobó texto de reemplazo. Los resultados no son aditivos. Ninguna prueba individual desplazó una historia previa. Omitir el control temprano favorecería además a dos reservados. Por eso no recomiendo aflojarlo.

**¿Alcanza con más texto?** Ninguno de los 20 prioritarios llegó a una ficha admisible con titular usando el resumen fuente completo, otra ventana elegible del mismo trabajo o una oración completa aislada del pasaje elegido. Tampoco apareció una nueva ficha admisible entre los reservados. El ensayo conserva el resto de la decisión y usa los redactores actuales. No prueba que el original carezca de evidencia. En [verificación de hechos](https://arxiv.org/abs/2608.25934v1) y [DASE](https://arxiv.org/abs/2609.19491v1) no quedó ninguna oración completa según el segmentador. El tope merece atención, pero ampliarlo solo no resolvió las omisiones observadas.

**¿Alcanza con mejorar el texto de la ficha?** En la simulación temprana, 19 prioritarios se incorporaron a la lista inicial. Solo seis terminaron en portada. El vigésimo ya cumplía el control de ficha, pero carecía del titular requerido. Nueve prioritarios no tenían ninguna coincidencia con el vocabulario de utilidad y ninguno de esos nueve entró en la simulación. Es una asociación, no una prueba de causalidad. No se estimó precisión global ni se atribuyeron las catorce ausencias exclusivamente al puntaje.

## Arquitectura propuesta

Un único recorrido local para producción, demo y evaluación. Conservar los componentes de agrupación, fechas, preferencias y archivo. Probar primero en paralelo con la lectura actual, sin alterar la selección del usuario.

1. **Extraer candidatos con procedencia.** Guardar por hallazgo el identificador de la versión primaria, posiciones de inicio y fin en el texto original, fragmentos de prueba, referencia y limitación. Mantener el texto normalizado solo para buscar. Aplicar el límite visual después de verificar. Conservar alternativas si corresponden a pruebas diferentes.
2. **Clasificar la relación antes de traducir.** Ampliar el tipo de hallazgo existente con modalidad, tarea, métrica, unidad, valores, dirección, referencia, alcance y calificador. Distinguir intervalo, nivel, cambio temporal, diferencia relativa, puntos porcentuales y factor. Representar máximo y promedio por separado. Una pareja de efectos se vincula por condición explícita.
3. **Validar afirmación por afirmación.** Cada valor debe apuntar a una cita que sustente la relación. Rechazar vínculos ambiguos, negaciones omitidas, cambios de población y saltos entre simulación y hardware. Si una pérdida altera el sentido del ahorro, ambos se muestran juntos o se omite la síntesis. Una cita original solo puede ocupar su lugar si es autosuficiente y el idioma está habilitado.
4. **Redactar desde hechos validados.** El castellano y el inglés deben conservar los mismos valores y restricciones. Separar la utilidad sugerida de lo observado. Reutilizar la misma representación en todas las vistas. Registrar por separado la falta de evidencia, de traducción, de titular y de espacio de pantalla.
5. **Evaluar utilidad una vez que haya respaldo.** Exponer desglose de puntaje y motivo de exclusión. Comparar en laboratorio el orden vigente con una variante que distinga evidencia, relevancia para una decisión y frescura. Mantener votos, umbrales y cupo durante esa comparación. Registrar cada incorporación y desplazamiento por hallazgo.

Para [Loom](https://arxiv.org/abs/2609.02649v1), una sola llamada por incidente debe seguir vinculada a resultados equivalentes en dos conjuntos e inferiores en otros dos. En [ADM-Planner](https://arxiv.org/abs/2609.29212v1) hay que conservar separados los seis episodios en vivo y los sesenta ensayos simulados. Son casos de diseño, nunca excepciones por autor, nombre o dominio.

## Orden de implementación y criterio de salida

| Prioridad propuesta | Entrega | Comprobación |
|---|---|---|
| Primera | Corregir intervalo frente a transición y añadir regresiones originales en ambos idiomas | Verificar semana, detalle, texto y JSON, incluidas pruebas negativas de unidades y condiciones. |
| Segunda | Prototipo de hallazgo con citas y validación independiente del idioma | Comparar el original con cada afirmación. Medir abstenciones y cifras sin respaldo además de fichas completas. |
| Tercera | Desglose de descartes y comparación de ranking | Mantener idénticas las fichas válidas entre variantes. Medir efecto de la lista inicial, vocabulario, diversidad y cupo por separado. |
| Antes de activar | Controles de nuevas fechas, etiquetados sin ver la selección | Exigir incorporaciones útiles verificadas y revisar toda pérdida, duplicado y afirmación nueva. Si no hay incorporaciones, la precisión de las novedades es desconocida. |

Si se persisten resultados, versionar y migrar sin sobrescribir decisiones, lecturas ni votos. No hace falta activar inferencia, añadir fuentes o cambiar la interfaz para probar la arquitectura.

## Repetición

El [diagnóstico](../../tests/audit_evidence.py) abre archivos temporales en modo de solo lectura, copia a memoria y usa el motor del repositorio. Requiere las capturas originales sin personalización, nombradas por fecha del corte. Las bases no se incluyen en Git. La herramienta usa dobles solo para observar candidatos y simular la admisión de un trabajo, sin modificar reglas persistentes.

```sh
.venv/bin/python -m tests.audit_evidence "$CORTES"/*.db --controls tests/controls_recovery41.csv
.venv/bin/python -m unittest tests.test_audit_evidence
```

Cada línea JSON corresponde a un control. Los campos `late` y `early` indican las dos simulaciones. `whole_ready`, `alternate_ready` e `isolated_ready` comprueban la admisión de la ficha antes del ranking. Aislar oraciones puede borrar contexto y solo se usa para diagnóstico.
