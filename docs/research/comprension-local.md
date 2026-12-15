# RADAR 3.1 y lectura semántica local

Ensayo del 14 de diciembre de 2026 en Mac Intel. Se mantiene la edición 3.1. La redacción experimental produjo seis borradores en castellano. Ninguno alcanzó la calidad necesaria para publicarse sin intervención. Es una valoración editorial del asistente, sin segundo anotador humano.

## Diseño

En el ensayo anterior BGE y el reordenador recuperaron el pasaje esperado en primera posición en 13 de 20 casos con pregunta automática. La primera oración nativa acertó en 17. El clasificador de inferencia textual aceptó 12 de 20 afirmaciones alteradas incluso con la oración correcta. Esta vez se conserva el pasaje elegido por RADAR y se evalúan la explicación de la medida, las relaciones entre los datos y una segunda lectura separada. No se añadió ninguna regla al motor.

Se descargaron los XML públicos de [EMNLP 2022](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2022.emnlp.xml), [LREC 2024](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2024.lrec.xml) y [COLING 2025](https://github.com/acl-org/acl-anthology/blob/master/data/xml/2025.coling.xml). Los tres volúmenes principales son distintos de los de la auditoría anterior. El adaptador de evaluación trata las actas como fuentes primarias y usa la fecha de incorporación de cada volumen como reloj común. No se comprobó solapamiento con datos de entrenamiento de los modelos.

| Volumen | Resúmenes | Candidatas | Completas 3.1 |
|---|---:|---:|---:|
| EMNLP | 826 | 9 | 0 |
| LREC | 1.554 | 21 | 0 |
| COLING | 757 | 17 | 0 |

Se tomaron las posiciones de un cuarto y tres cuartos de cada lista de candidatas ordenada por URL, redondeando hacia abajo desde el índice cero. La comparación directa es de seis estudios. No se hizo inferencia sobre las otras 41 candidatas.

## Revisión de los borradores

| Original | Hallazgo de la revisión |
|---|---|
| [Memoria y predicción de texto](https://aclanthology.org/2022.emnlp-main.382/) | Conservó 18,70 y 15,37. Usó «perplexidad» y no distinguió la probabilidad asignada al texto de contar aciertos. |
| [Correcciones de usuarios](https://aclanthology.org/2022.emnlp-main.644/) | Conservó «más del 15 %». Añadió «en tiempo real» sin respaldo en el pasaje. |
| [Texto a glosas](https://aclanthology.org/2024.lrec-main.1266/) | Confundió la representación intermedia con la traducción completa. El resumen fuente alterna BLEU y BLUE-1. |
| [Descripciones de productos](https://aclanthology.org/2024.lrec-main.77/) | Conservó ambos máximos. Dejó siglas sin explicar y una frase poco clara en castellano. |
| [Preferencias de usuario](https://aclanthology.org/2025.coling-main.323/) | Conservó el ahorro del 80 % al 90 % en entrenamiento adicional. No explicó la referencia PEFT ni el ahorro en el titular. |
| [Lectura incremental](https://aclanthology.org/2025.coling-main.590/) | Conservó la pérdida de 2,2 puntos pero llamó «encriptador» al codificador e inventó una tarea de traducción. |

## Verificación

Se redactaron seis pares de control en español a partir de los pasajes. Cada par incluye una afirmación respaldada y una alteración deliberada. Las etiquetas no se envían a los modelos. La columna de 3.1 corresponde únicamente al control interno de consistencia, no a una decisión de portada.

| Afirmaciones aceptadas | Consistencia 3.1 | Verificador local | Coincidencia de ambos |
|---|---:|---:|---:|
| Respaldadas | 4/6 | 6/6 | 4/6 |
| Alteradas | 4/6 | 4/6 | 3/6 |

El segundo modelo detectó la cifra modificada y el cambio de «más» a «menos». Aceptó invertir la dirección de una traducción, intercambiar dos métricas, generalizar un ahorro parcial al entrenamiento total y convertir una pérdida en una ganancia. Las dos redes tienen pesos diferentes pero pertenecen a la misma familia. No constituyen una verificación externa independiente.

En los borradores reales, el verificador aceptó cinco de seis al evaluar juntos titular, resultado y explicación. Rechazó solo el de glosas. Los controles de consistencia de la frase principal también aceptaron cinco y la prueba de legibilidad aceptó seis. La verificación automática no evaluó la aplicación hipotética ni el límite.

## Ejecución

Se usó llama.cpp b13171 para CPU en modo offline, cuatro hilos y temperatura cero. Los dos archivos GGUF de Qwen3 ya estaban descargados. Se leyeron directamente sin iniciar Ollama ni contactar con servicios de inferencia. La mediana fue de 38,08 segundos por borrador y 8,16 segundos por afirmación de control. Las corridas se solaparon y usaron caché de prefijo temporal. Son mediciones de este equipo, no una comparación de latencia con el motor base.

- Qwen3 4B Instruct, SHA-256 `85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9`
- Qwen3 1.7B, SHA-256 `3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6`

Guardar los XML en un directorio temporal y definir las rutas locales de LLAMA, AUTHOR y VERIFIER. Los resultados y modelos quedan fuera del repositorio.

```sh
work=$(mktemp -d)
export RADAR_HOME="$work/profile"
python -m tests.audit_proceedings "$XML"/2022.emnlp.xml "$XML"/2024.lrec.xml "$XML"/2025.coling.xml > "$work/base"
python -m tests.comprehension_sample "$work/base" > "$work/sample"
python -m tests.comprehension_sample "$work/sample" --probes > "$work/probes"
python -m tests.local_comprehension draft --binary "$LLAMA" --model "$AUTHOR" --input "$work/sample" > "$work/drafts"
python -m tests.local_comprehension verify --binary "$LLAMA" --model "$VERIFIER" --input "$work/probes" > "$work/verdicts"
python -m tests.comprehension_sample "$work/sample" --drafts "$work/drafts" > "$work/claims"
python -m tests.local_comprehension verify --binary "$LLAMA" --model "$VERIFIER" --input "$work/claims" > "$work/review"
```
