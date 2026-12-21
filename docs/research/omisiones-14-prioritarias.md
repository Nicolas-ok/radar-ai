# Qué se pierde en las 14 investigaciones prioritarias

**Decisión recomendada.** Mantener P1 en pausa. Probar primero cuatro fichas que podrían entrar sin desplazar otra lectura. Para una quinta, medir explícitamente el costo de perder COOPA. Mantener los umbrales actuales.

## Cómo se comprobó

Revisé los resúmenes originales v1 archivados de los [14 controles P](../../tests/controls_evidence45.csv) de los [seis cortes de 2026](validacion-rad42-45.md). Son resultados comunicados por los autores, sin replicación ni revisión del texto completo. Las etiquetas indican interés editorial previo, no una obligación de publicar.

En copias en memoria sin personalización se recalcularon las decisiones con 4.5.0. Para reproducir la selección, usar [probe](../../tests/audit_evidence.py) sobre cada captura tras ejecutar db.ingest([], now) con el cierre de las 23:59 UTC. Primero se observó la edición bilingüe real reconstruida. Después se simuló que una sola ficha por vez superaba publishable, recalculando la lista inicial y conservando el resto de las reglas. Los números siguientes son la prioridad marginal simulada y el mínimo exigido por [with_week](../../radar/explore.py), redondeados después de comparar. No son probabilidades. No se escribió ninguna edición ni se alteró el perfil.

En 13 casos la primera barrera fue una comparación incierta. En el restante faltó un titular específico. Ninguno quedó fuera por cupo. Ni usar el resumen entero ni cambiar al pasaje alternativo produjo por sí solo una ficha lista en las pruebas del auditor. Las 16 citas detectadas en estos trabajos se conservaron, pero solo dos tenían una relación estructurada. Conservar texto no garantiza que se pueda explicar qué se comparó.

## Cuatro candidatos sin desplazamiento en la simulación individual

1. **21 mayo · [Pruebas de software](https://arxiv.org/abs/2605.22175v1) · 54,71 / 50.** La detección media bajó del 71,04 % al 39,81 % al cambiar de mutaciones convencionales a otras generadas por agentes. Sirve para elegir pruebas más exigentes. Cambiaron los defectos introducidos, no se demostró que el código tuviera menos errores. Separar el promedio de los resultados de un modelo individual.
2. **28 mayo · [Verificación de afirmaciones](https://arxiv.org/abs/2605.29712v1) · 57,45 / 50.** El razonamiento guiado usó más de un 80 % menos de tokens frente al razonamiento abierto sin guía. La calidad competitiva se midió frente a otras alternativas más costosas. Conservar ambas referencias y evitar prometer igual calidad con ese ahorro.
3. **4 junio · [Herramientas para agentes](https://arxiv.org/abs/2606.06284v1) · 64,57 / 50.** En 102 tareas, mostrar una herramienta por paso en lugar de 100 redujo aproximadamente un 90 % los tokens frente al menú completo. El éxito agregado igualó al mejor método causal de comparación. Es la primera ficha que probaría porque permite decidir qué herramientas mostrar sin confundir las dos referencias.
4. **11 junio · [Navegación robótica](https://arxiv.org/abs/2606.12550v1) · 71,01 / 55.** Los autores informan un 37 % más de éxito medio y un 52 % menos de intervenciones por misión frente a los métodos de referencia. Incluyeron evaluación offline y seis entornos reales. Preservar el denominador por misión y evitar atribuir ambos promedios a cada entorno.

## Un candidato que desplaza información diferente

5. **25 junio · [Cuándo detener un agente](https://arxiv.org/abs/2606.27009v1) · 66,74 / 50.** En 60 preguntas de HotpotQA, detenerse por similitud semántica sin juez ahorró un 38 % de tokens operativos frente al máximo de iteraciones. La diferencia de calidad observada fue pequeña (ΔIS −0,004, p = 0,81). Eso no prueba equivalencia. Evaluar con un juez en cada ronda anuló la ventaja económica. Mantener juntas la variante favorable y la adversa.

Al entrar este trabajo, [COOPA](https://arxiv.org/abs/2606.27611v1) cae de 52,99 a 48,99 frente al mínimo de 50 por la penalización de cuatro puntos al repetir tema. COOPA trata modelado de problemas de optimización y reporta hasta 6,7 puntos porcentuales de mejora. Son decisiones distintas para el lector. Registrar esta pérdida como tal y evaluar ambas fichas juntas antes de cambiar la diversidad.

## Ocho comparaciones que seguirían bajo el mínimo

6. **21 mayo · [Evaluación interactiva](https://arxiv.org/abs/2605.22047v1) · 46,85 / 50.** En 468 casos simulados y 15 modelos, buscar evidencia por turnos redujo la exactitud diagnóstica un 12,75 % y la calidad de la evidencia un 24,36 % frente al contexto completo. Útil para diseñar evaluaciones. Limitar el alcance al simulador y no traducir los porcentajes a puntos.
7. **4 junio · [Detección de intrusiones](https://arxiv.org/abs/2606.05844v1) · 48,39 / 50.** En la evaluación, la detección de ataques inéditos pasó del 45 % al 87,4 % y los falsos positivos del 8,5 % al 2,3 %. Mostrar ambas tasas para juzgar el costo de alertas. Evitar mezclarlas con la puntuación compuesta de calidad de las reglas.
8. **4 junio · [Reparación de redes](https://arxiv.org/abs/2606.06212v1) · 44,39 / 50.** Frente a modelos base, los agentes mejoraron en promedio un 12 % en eficacia de reparación y un 17 % en seguridad. Mantener ambas métricas. El resumen no permite convertir seguridad en cantidad de incidentes evitados.
9. **18 junio · [Datos clínicos estructurados](https://arxiv.org/abs/2606.19509v1) · 49,89 / 55.** Con ejemplos y evidencia de atributos, el desacuerdo de atribución bajó de 1,54 a 0,38 y la exactitud pasó del 49 % al 75,3 %. Separar el índice sin porcentaje del acierto y del experimento posterior de calibración. Útil para evaluar modelos, sin inferir beneficio clínico.
10. **18 junio · [Cuándo pedir aclaraciones](https://arxiv.org/abs/2606.19559v1) · 42,58 / 55.** En ALFWorld-Clarification, la mejora media de F1 en cinco modelos fue del 73 % frente a ReAct+UE y del 36 % frente a UAM. Son dos referencias, no un intervalo. Evitar extrapolar a todas las tareas del agente.
11. **18 junio · [Fallos robóticos](https://arxiv.org/abs/2606.19598v1) · 52,76 / 55.** Fail-RAG superó en promedio por 25 puntos porcentuales a modelos visuales de lenguaje sin adaptar en cinco tipos de operación. Es el caso más cercano al mínimo de este grupo. Conservar la unidad y separar detección de prevención de fallos.
12. **18 junio · [Grafos de documentos judiciales](https://arxiv.org/abs/2606.19710v1) · 36,11 / 55.** La duplicación de nodos en documentos largos cayó del 17,78 % al 11,17 %. Importa para extracción documental. El 50 % de ahorro corresponde al tiempo total de procesamiento, no a la duplicación.
13. **25 junio · [Compresión de modelos](https://arxiv.org/abs/2606.26002v1) · 40,72 / 55.** La compresión del almacenamiento de parámetros fue de 5,99× a 6,72×. La exactitud mejoró un 3,83 % en una configuración y cayó entre un 0,55 % y un 5,62 % en las demás. No asociar la máxima compresión con la única ganancia sin conocer la correspondencia.

## Una ficha sin titular contextual

14. **21 mayo · [Manipulación bimanual](https://arxiv.org/abs/2605.21710v1) · sin puntuación final.** La ficha mencionó el ajuste de un modelo del 46 % al 77 % sin identificar la aplicación. Para decidir si la técnica se transfiere al robot interesa RotateBox-Pitch. El éxito pasó del 38 % al 93 % en simulación y del 35 % al 82 % en hardware. Un titular posible sería «Cómo cambia el éxito al girar una caja en simulación y en un robot real». El simulador de admisión mantuvo el filtro de titular, por lo que se desconoce si entraría.

## Condición para avanzar

Probar con ejemplos originales que cada cifra conserve su métrica, unidad, referencia, escenario y limitación. Si la relación es ambigua, mantener la cita sin promover la ficha. Repetir luego en fechas independientes, medir incorporaciones y desplazamientos por hallazgo y revisar cada nueva afirmación contra el original. Los cinco ingresos simulados no cuentan como recuperación comprobada.
