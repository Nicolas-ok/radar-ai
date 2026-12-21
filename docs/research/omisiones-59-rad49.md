# Las 59 investigaciones que no llegaron a portada

**Recomendación editorial.** Mantener P1 en pausa y conservar los umbrales actuales. Priorizar las fichas que permiten tomar una decisión con medidas comparables y límites visibles. De 16 investigaciones prioritarias, 12 entrarían en la simulación conjunta. Entre las 43 de reserva, 15 también pasarían por separado si se omitiera el requisito de calidad. El puntaje por sí solo no resuelve la selección.

## Qué probar primero

1. **Mediciones frente a proyecciones.** En [Tool Attention](https://arxiv.org/abs/2604.21816v1) se midieron tokens en simulación. Mostrar el ahorro de dinero o latencia como resultado observado sería engañoso. En la ficha 53 también importa el requisito de repetición estable.
2. **Mantener las comparaciones por configuración.** TrACE (11) necesita dos presupuestos de llamadas por dos tareas. Nautilus (20) necesita dos máximos ligados a dos GPU. Conservar cada pareja o elegir una sola comparación completa.
3. **Nombrar la tarea antes de redactar el titular.** En las fichas 13, 15, 34, 35 y 58 ya hay texto, pero el titular no identifica la aplicación. Además, el resumen de la 58 confunde generar scripts con completar tareas y el de la 13 permite leer una mejora máxima como nivel final. Agregar solo un título dejaría intactos esos errores.
4. **Conservar cuándo falla.** En el caso 49 el resultado favorable desaparece con memoria larga. En el 23 una instrucción genérica invierte el beneficio. Si se pierde esa condición, mantener la investigación fuera de portada.

## Cómo leer los resultados

Revisé los resúmenes v1 archivados en los [seis cortes históricos](validacion-rad46-49.md) de 2026. Son resultados que informan los autores. No se replicaron los experimentos ni se revisaron los artículos completos. **P** indica una decisión concreta para desarrollo, IA o robótica con evidencia y límites identificables. **R** reserva el estudio por especialización, comparación incompleta o aplicación poco clara. Las etiquetas son juicio editorial posterior a la validación. Estas fechas ya son material de diagnóstico para futuras iteraciones.

El primer freno corresponde a la edición bilingüe de 4.6.0. Hubo 49 comparaciones inciertas, 4 fichas incompletas, 5 titulares ausentes y una cita en inglés que quedó por puntaje (45). En la edición exclusivamente en español esa cita tampoco es admisible. Ningún descarte inicial fue por cupo.

**Entra solo** simula la admisión de una ficha a la vez y, cuando falta titular, utiliza el título de la fuente como sustituto para probar el filtro. Se recalcula la lista del día y se conservan el ranking, la diversidad y el resto de las reglas. No se evalúa la calidad de una traducción hipotética. En la segunda simulación se admiten juntas las P de cada día. Entran las mismas doce P y quedan fuera ATI (15), bandits (23), recuperación (37) y BEACON (45). Ninguna simulación desplazó las tres noticias originales. No permite estimar la precisión editorial futura.

El [auditor](../../tests/audit_omissions.py) usa copias en memoria y [controles separados del producto](../../tests/controls_omissions49.csv). Para repetir con los seis archivos originales de 4.6.0, sin personalización y nombrados por fecha, ejecutar lo siguiente.

```sh
RADAR_HOME="$(mktemp -d)" .venv/bin/python -m tests.audit_omissions "$CORTES"/*.db
```

## 2026-04-09

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 1 | [Intenciones de red](https://arxiv.org/abs/2604.07264v1) | R | Comparación | No | En 193 solicitudes viables, compilar el 98,4 % y acertar el sentido del 87,6 % son logros distintos. Reservar para validación de agentes, sin extrapolar los 47 rechazos. |
| 2 | [Formalización matemática](https://arxiv.org/abs/2604.07455v1) | R | Ficha | Sí | 39 secciones en 24 días activos con supervisión. Útil como experiencia de trabajo, sin referencia de horas humanas o defectos para inferir ahorro. |
| 3 | [Blink](https://arxiv.org/abs/2604.07609v1) | R | Comparación | No | Separar latencia del primer token, de los siguientes y energía. Son máximos en distintas condiciones de carga. Faltan resultados comparables para elegir servidor. |
| 4 | [Música interactiva](https://arxiv.org/abs/2604.07612v1) | R | Comparación | No | Muestreo 5,4 veces más rápido, pero ambos modelos ya operaban en tiempo real. Falta medir la diferencia percibida. |
| 5 | [Planificación vehicular](https://arxiv.org/abs/2604.07944v1) | R | Comparación | Sí | El modelo reducido se aproxima al docente en nuScenes. Falta cuantificar el margen y verificar latencia a bordo. |
| 6 | [Contexto largo](https://arxiv.org/abs/2604.07981v1) | R | Comparación | No | En seis pruebas, pasar del 46,3 % al 54,0 % implica 7,7 puntos. El resumen usa porcentaje y no desglosa tareas. Conservar extremos. |
| 7 | [IoT-Brain](https://arxiv.org/abs/2604.08033v1) | R | Comparación | Sí | Mejora del 37,6 % en éxito frente a métodos intensivos en búsqueda. No mezclar la prueba de tokens con ancho de banda del despliegue real. |
| 8 | [Seguimiento educativo](https://arxiv.org/abs/2604.08263v1) | R | Comparación | No | AUC superior a 0,80 con el 10 % del conjunto. El máximo de 0,90 no se atribuye a esa misma fracción. |
| 9 | [ProMedical](https://arxiv.org/abs/2604.08326v1) | R | Comparación | Sí | Distinguir exactitud y cumplimiento de seguridad. El resumen no da tasas iniciales ni evidencia de desempeño clínico. |
| 10 | [Selección de datos de conducción](https://arxiv.org/abs/2604.08366v1) | R | Comparación | No | Hasta un 80 % menos de datos en una métrica de conducción. Falta vincular el máximo con una configuración y su calidad. |
| 11 | [TrACE](https://arxiv.org/abs/2604.08369v1) | P | Comparación | Sí | Decidir cuándo detener el muestreo. Con cuatro muestras de referencia ahorra 33 % y 39 % de llamadas, con ocho ahorra 55 % y 65 %, respectivamente en GSM8K y MiniHouse. Igual exactitud observada en 50 y 30 casos. |
| 12 | [Razonamiento visual](https://arxiv.org/abs/2604.08476v1) | R | Comparación | No | La inconsistencia baja del 24,5 % al 1,7 %. El 13 % adicional corresponde a localizar evidencia visual. Falta atribuir los cambios por modelo. |
| 13 | [ExecTune](https://arxiv.org/abs/2604.09741v1) | P | Titular | Sí | Presupuestar inferencia en matemáticas y código. Hasta 9,2 % de mejora en exactitud y hasta 22,4 % menos costo. El 9,2 % no es la exactitud final ni consta que coincidan los máximos. |

## 2026-04-16

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 14 | [Revisión científica asistida](https://arxiv.org/abs/2604.13940v1) | P | Ficha | Sí | 22.977 artículos recibieron revisión identificada en menos de un día. Sirve para dimensionar una primera lectura. Separar preferencias de encuesta y detección medida contra una revisión automática simple. |
| 15 | [ATI](https://arxiv.org/abs/2604.13959v1) | P | Titular | No | Ajustar exposición antes de recurrir a la nube. En la cámara móvil con inferencia repartida, la exactitud pasó de 53,8 % a 88 % y las invocaciones remotas bajaron 43,3 % frente a la exposición automática. |
| 16 | [Enrutamiento de expertos](https://arxiv.org/abs/2604.14419v1) | R | Comparación | No | El corte temprano ahorra 25 % de operaciones de expertos a cambio de 0,12 % más de perplejidad. Modelos pequeños y pruebas heterogéneas limitan la extrapolación. |
| 17 | [Temperatura de baterías](https://arxiv.org/abs/2604.14566v1) | R | Comparación | No | El error cuadrático medio baja 49,1 % frente al modelo de datos. Falta el error térmico absoluto para valorar su uso. |
| 18 | [Desinformación financiera](https://arxiv.org/abs/2604.14640v1) | R | Ficha | Sí | 95,4 % y 96,3 % corresponden a conjuntos público y privado. No hay cambio temporal ni comparación que permita decidir un reemplazo. |
| 19 | [CoTEvol](https://arxiv.org/abs/2604.14768v1) | R | Comparación | No | Más de 30 % en síntesis correcta y 6,6 % medio en ocho pruebas matemáticas son etapas distintas. Falta costo de producir los datos. |
| 20 | [Nautilus](https://arxiv.org/abs/2604.14825v1) | P | Comparación | Sí | Elegir compilador por GPU. Máximos de rendimiento de 23 % en GH200 y 42 % en RTX 5090 frente a otros compiladores, en 150 configuraciones. No extenderlos a kernels manuales. |
| 21 | [GenRec](https://arxiv.org/abs/2604.14878v1) | R | Comparación | Sí | En un mes de prueba A/B crecieron clics y transacciones un 9,5 % y un 8,7 %. Faltan denominadores para hablar de conversión. |
| 22 | [RACER](https://arxiv.org/abs/2604.14885v1) | R | Comparación | No | Más del doble de velocidad frente a decodificación autorregresiva. Conviene verificar condiciones de carga, hardware y fidelidad antes de recomendar migración. |
| 23 | [Bandits con LLM](https://arxiv.org/abs/2604.14961v1) | P | Comparación | No | En MIND la instrucción específica redujo 19 % el arrepentimiento acumulado frente a LinUCB. La genérica lo aumentó en ambos entornos. La elección de instrucción cambia el signo del resultado. |
| 24 | [Detección en el dispositivo](https://arxiv.org/abs/2604.14987v1) | R | Comparación | Sí | Distinguir detección e identificación y los dos niveles de señal. Superar el 97 % en ambas depende de una relación señal-ruido superior a 20 dB. |
| 25 | [G-PARC](https://arxiv.org/abs/2604.16533v1) | R | Comparación | Sí | Menos parámetros para simular mallas. Sin magnitud comparable del error ni costo de ejecución, la ventaja práctica queda abierta. |

## 2026-04-23

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 26 | [CHASM](https://arxiv.org/abs/2604.20511v1) | R | Ficha | No | Persisten errores al detectar publicidad encubierta aun con ajuste. Faltan tasas por modalidad para estimar la carga de moderación. |
| 27 | [SafeRedirect](https://arxiv.org/abs/2604.20930v1) | R | Comparación | No | La generación insegura media pasa del 71,2 % al 8 % en una sola interacción. El 55 % es otra referencia. Falta el costo en respuestas legítimas. |
| 28 | [Clasificación con diffMCC](https://arxiv.org/abs/2604.21252v1) | R | Comparación | Sí | Macro F1 y MCC mejoran 4,9 % y 8,5 % en promedio frente a entropía cruzada ponderada. La eliminación de variables es otra comparación. |
| 29 | [Revisión automática de código](https://arxiv.org/abs/2604.21282v1) | P | Comparación | Sí | En 262 ejemplos equilibrados, sensibilidad del 100 % con precisión del 62,9 %. La revisión adicional aporta 10,3 puntos de precisión. Útil para presupuestar revisión humana, sin prometer cobertura real. |
| 30 | [Itinerarios](https://arxiv.org/abs/2604.21354v1) | R | Comparación | No | Las mejoras de 6,67 % y 11,82 % pertenecen a pruebas distintas. Falta concretar qué restricciones pasan a cumplirse. |
| 31 | [Previsión de inventario](https://arxiv.org/abs/2604.21567v1) | R | Comparación | No | Distinguir el error de previsión de la disminución del 27,5 % en faltantes. El resumen no acredita que el efecto se repita en otra operación. |
| 32 | [CoFEE](https://arxiv.org/abs/2604.21584v1) | R | Comparación | Sí | El costo cae 53,3 % y se generan 29 % menos variables. Falta traducir la puntuación de éxito a calidad predictiva fuera de la prueba. |
| 33 | [Tool Attention](https://arxiv.org/abs/2604.21816v1) | P | Comparación | Sí | Decidir si cargar definiciones de herramientas bajo demanda. En simulación los tokens de herramientas por turno pasan de 47.300 a 2.400. Costo, latencia y éxito de agentes en uso son proyecciones. |
| 34 | [Flujos científicos](https://arxiv.org/abs/2604.21910v1) | P | Titular | Sí | En 150 consultas el acierto exacto de intención pasó del 44 % al 83 %. La transferencia bajó 92 % con generación diferida. Separar los componentes antes de atribuir beneficios. |
| 35 | [SwarmDrive](https://arxiv.org/abs/2604.22852v1) | P | Titular | Sí | En un prototipo de cruce, éxito de 68,9 % a 94,1 % frente a un modelo local y latencia de 510 a 151,4 ms frente a nube. Más vehículos aumentan pérdidas. No valida una red 6G real. |
| 36 | [IntrAgent](https://arxiv.org/abs/2604.22861v1) | R | Comparación | No | 13,2 % medio de mejora entre dominios en siete modelos. Falta saber qué dominios mejoran y cuántas consultas adicionales necesita. |

## 2026-04-30

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 37 | [Recuperación durante el razonamiento](https://arxiv.org/abs/2604.26649v1) | P | Comparación | No | Cuándo buscar evidencia. La mejora absoluta media de F1 de 10,1 se calcula frente a RAG estándar y el 47 % menos de llamadas frente a búsquedas a intervalos fijos. No unir las referencias. |
| 38 | [AutoSP](https://arxiv.org/abs/2604.27089v1) | R | Comparación | No | Hasta 2,7 y 2,5 veces más contexto de entrenamiento según fabricante. No describe la longitud utilizable en inferencia. |
| 39 | [Atención en modelos biológicos](https://arxiv.org/abs/2604.27124v1) | R | Comparación | No | En seis conjuntos, separar la métrica de representación del entrenamiento hasta 10 % más rápido. El dominio restringe la transferencia a otros modelos. |
| 40 | [MetaSymbO](https://arxiv.org/abs/2604.27300v1) | R | Comparación | No | Simetría y periodicidad miden propiedades distintas. Las mejoras máximas no demuestran resistencia física ni fabricación viable. |
| 41 | [Diseño mecánico modular](https://arxiv.org/abs/2604.27962v1) | R | Comparación | Sí | 78,6 % de las trayectorias mejoran, sin indicar cuántas alcanzan tolerancias de diseño. No combinar máximos de validez y error. |
| 42 | [FreeOcc](https://arxiv.org/abs/2604.28115v1) | R | Comparación | No | Más del doble en métricas de ocupación frente a métodos autosupervisados en una prueba. La transferencia a otros entornos es otro experimento. |

## 2026-05-07

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 43 | [Destilación de sistemas dinámicos](https://arxiv.org/abs/2605.05975v1) | R | Comparación | Sí | SSIM mejora 23,1 % a igual presupuesto frente a entrenamiento desde cero. La métrica de imagen no acredita conservación física. |
| 44 | [DiBA](https://arxiv.org/abs/2605.05994v1) | R | Comparación | Sí | Exactitud de tokens y clasificación de audio mejoran en dos sustituciones de componentes. No resumir como rendimiento de un único modelo. |
| 45 | [BEACON](https://arxiv.org/abs/2605.06078v1) | P | Puntaje | No | En tareas largas de ALFWorld, éxito del 53,5 % al 92,9 % y uso efectivo de muestras del 23,7 % al 82 %. Sirve para evaluar entrenamiento. La cita en inglés pasa el filtro bilingüe y obtiene 49 sobre un mínimo de 50. |
| 46 | [PoTAcc](https://arxiv.org/abs/2605.06082v1) | R | Comparación | No | Hasta 3,6 veces de aceleración y 78 % de reducción energética frente a CPU en placas concretas. Falta saber si coinciden los máximos. |
| 47 | [Predicción de longevidad](https://arxiv.org/abs/2605.06438v1) | R | Comparación | No | Mejoras en Suecia y Alemania occidental, resultados comparables en Suiza y Japón. La ventaja depende del régimen de datos. |
| 48 | [Clasificación de fauna](https://arxiv.org/abs/2605.06726v1) | R | Comparación | No | Exactitud equilibrada de 0,83 y AUC de 0,92 en detección binaria horaria de elefantes. No extender al conjunto de especies. |
| 49 | [Control adaptativo](https://arxiv.org/abs/2605.06877v1) | P | Comparación | Sí | En un manipulador, el error cae 12 y 19 puntos con memoria corta y ajustada. Con memoria larga desaparece la ventaja y 4 de 10 entrenamientos divergen o colapsan. Útil para elegir el historial del controlador. |
| 50 | [Traducción entre compiladores](https://arxiv.org/abs/2605.08247v1) | P | Comparación | Sí | Hasta 44 puntos de ventaja al traducir representaciones intermedias. Evaluar interoperabilidad y mantener verificación determinista. La cifra no mide compilaciones completas ni velocidad. |
| 51 | [Agentes médicos](https://arxiv.org/abs/2605.08257v1) | R | Comparación | No | 8,7 % es la tasa residual de éxito de ataques en la evaluación. Sin referencia agregada equivalente ni validación asistencial, evitar una recomendación de uso. |

## 2026-05-14

| N.º | Estudio y resumen original | Prioridad | Primer freno | Entra solo | Lectura editorial |
|---:|---|:---:|---|:---:|---|
| 52 | [Memoria personalizada](https://arxiv.org/abs/2605.14177v1) | R | Comparación | No | La mejora de recuperación corresponde a MemoryQuest. El 89–98 % de preferencia proviene de jueces automáticos y la comprobación humana cubre subconjuntos. |
| 53 | [Automatización periódica](https://arxiv.org/abs/2605.14237v1) | P | Comparación | Sí | Reproducir una secuencia validada redujo entre 93,3 % y 99,98 % los tokens mensuales en tareas periódicas. Probar primero rutinas estables. El intervalo de ahorro no describe la tasa de éxito. |
| 54 | [Enrutamiento latente](https://arxiv.org/abs/2605.14323v1) | R | Comparación | No | Ganancia media de 6,6 puntos con pocos datos en cuatro conjuntos y seis modelos. Falta distribución por tarea y costo adicional. |
| 55 | [Composición de expertos físicos](https://arxiv.org/abs/2605.14546v1) | R | Comparación | Sí | Tres reducciones de error de extrapolación frente al modelo de cada familia. La utilidad depende de identificar el régimen y de la calibración disponible. |
| 56 | [Memoria emocional](https://arxiv.org/abs/2605.14833v1) | R | Comparación | No | Las ganancias máximas miden dimensiones de una evaluación conversacional. La muestra limitada impide generalizar satisfacción o bienestar. |
| 57 | [Planificación en simulación](https://arxiv.org/abs/2605.14851v1) | R | Comparación | Sí | Las métricas de misión y costo son de un simulador especializado. No sustentan una decisión general de desarrollo ni una validación de campo. |
| 58 | [Pruebas web](https://arxiv.org/abs/2605.15281v1) | P | Titular | Sí | En 176 escenarios de cuatro aplicaciones, generar scripts pasó del 55 % al 93 %. Crear las pruebas tomó 75 % menos tiempo frente a autoría manual. Generar un script no equivale a ejecutarlo correctamente. |
| 59 | [Longitud de contexto](https://arxiv.org/abs/2605.15413v1) | R | Comparación | No | En su banco de 118 modelos ninguno completó 2.048 tokens. Sin aislar los límites de ejecución y hardware sería engañoso atribuirlo a todos los transformers. |
