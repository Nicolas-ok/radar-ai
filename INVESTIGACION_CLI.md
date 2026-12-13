# RADAR · Qué aprender de ocho proyectos de r/CLI

12 de diciembre de 2026 · Investigación de producto y lectura del archivo local

## Decisión recomendada

Priorizaría **entender un resultado en dos teclas**. Primero ver el hallazgo, después poder preguntar «¿contra qué lo probaron?» y saltar al pasaje exacto. La segunda apuesta es recuperar historias por lo que uno recuerda, aunque no conozca el título ni la terminología del paper.

La restricción de diseño son cinco minutos por día. Diez historias dejan 30 segundos por historia si se les da el mismo tiempo. Una alternativa más útil para probar es dedicar un minuto a recorrer diez titulares, tres a profundizar en dos trabajos y uno a guardar o votar. Es un objetivo de diseño pendiente de medir.

## Cómo se hizo la selección

Consulté la [portada](https://www.reddit.com/r/CLI/), la [vista Top](https://www.reddit.com/r/CLI/top/) y búsquedas dirigidas sobre noticias, RSS, papers, búsqueda y lectura. Revisé los README de los ocho repositorios. Las páginas de Reddit indexadas corresponden a distintos momentos. Para hubtui, lumen, Tart y Markdown Previewer usé la ficha del listado y la documentación del proyecto. No pude verificar todos los comentarios. Es una muestra cualitativa. No instalé los ocho programas ni medí su rendimiento.

Ordené por frecuencia del problema para un lector diario, ganancia de confianza, ajuste a 80×24 y costo de mantenerlo local. Las prioridades son juicios de diseño. En cada caso distingo la función documentada de la propuesta.

## 1 · arxiv-toolkit — consultar la prueba

[Publicación](https://www.reddit.com/r/CLI/comments/1ucxalx/arxivtoolkit_search_arxiv_and_read_papers_as/) · [Repositorio](https://github.com/aliildan/arxiv-toolkit)

Ofrece búsqueda por campo y lectura por sección. Intenta HTML nativo, ar5iv y finalmente PDF. Su paginación respeta secciones y distingue dónde continuar.

**Adaptación prioritaria.** En la ficha, ofrecer Resultado, Comparación y Límite, cada uno asociado al fragmento que lo sustenta. Empezar por el resumen ya almacenado. Si el comparador falta, decir «El resumen no identifica la referencia». Solo a pedido consultar HTML del original autorizado. Mantener procedencia y versión junto al fragmento. Una corrección invalida sus referencias.

**Prueba decisiva.** Desconectar la Mac, abrir evidencia y comprobar que cada cifra siga enlazada a una frase local. Probar una negación, dos experimentos con métricas distintas y un retiro. Un valor extraído de otro experimento es un fallo aunque el número exista en el texto.

## 2 · Devskim — recorrer y recuperar sin perder posición

[Publicación](https://www.reddit.com/r/CLI/comments/1tazvvo/tui_for_aggregating_hackernews_reddit_lobsters/) · [Repositorio](https://github.com/emarkou/devskim)

Unifica Hacker News, Reddit, Lobsters y GitHub Trending. Ofrece búsqueda con /, filtros de origen, copia de enlace y lectura de contenido y comentarios en paneles.

**Adaptación prioritaria.** Buscar en castellano y en el título original con una sola consulta. Buscar «acero» debe encontrar «steels» cuando la ficha en castellano lo documenta. Esc devuelve la posición por identidad incluso tras actualizar. En pantalla angosta usar la misma columna. Si alguna vez se incorpora conversación pública, separarla del respaldo científico.

**Criterio.** Recorrer resultados y copiar un enlace no debe marcar lectura, votar, consumir lugares ni enviar consultas a terceros.

## 3 · lumen — filtros que explican qué hay disponible

[Publicación](https://www.reddit.com/r/CLI/comments/1vrwlei/lumen_a_zeroconfig_tui_for_exploring_jsonlogfmt/) · [Documentación](https://nightbuildlabs.github.io/lumen/) · [Repositorio](https://github.com/nightbuildlabs/lumen)

Descubre campos en los registros que recibe y autocompleta consultas según los datos reales.

**Adaptación.** Al escribir /, sugerir temas presentes en la semana con cantidad, por ejemplo «Materiales · 2» solo si hay dos trabajos distintos. Después de elegir un tema, recalcular cuántos quedan sin leer. Ofrecer borrar el último filtro cuando la intersección sea vacía. Evitar exigir una sintaxis de consulta.

**Riesgo.** La clasificación temática local es parcial. Mostrar «Sin tema reconocido» y permitir buscar por texto aunque no haya etiqueta. Contar cada trabajo una vez en el total aunque pertenezca a dos temas.

## 4 · hubtui — hacer visible qué se agrupó

[Publicación](https://www.reddit.com/r/CLI/comments/1ybf844/im_proud_to_introduce_hubtui/) · [Repositorio](https://github.com/davidhfrankelcodes/hubtui)

Agrupa versiones y muestra alias de una imagen con el mismo digest. Aclara cuando solo examinó una parte de las etiquetas.

**Adaptación.** En evidencia, distinguir canales, trabajos y pruebas independientes. Dos canales de arXiv pueden apuntar al mismo manuscrito. Una versión nueva merece una comparación de cambios. Una réplica con datos propios merece otra ficha enlazada. El identificador de trabajo y la versión son más fiables que la semejanza del título.

**Caso observado.** En la copia del perfil el estudio de aceros aparecía en ambos canales con el mismo texto. El segundo anuncio carecía de fecha original propia. La corrección evita la falsa marca de actualización en esa situación. Falta una interfaz para comparar revisiones reales.

## 5 · tablecli — comparar solo lo comparable

[Publicación](https://www.reddit.com/r/CLI/comments/1yauo8p/tablecli_a_terminal_ui_for_databases_in_one_15_mb/) · [Repositorio](https://github.com/tablecli/tablecli)

Permite navegar relaciones, comparar resultados y conservar consultas. La navegación por relaciones es especialmente útil para antecedentes.

**Adaptación.** Elegir dos guardados y ver tarea, muestra, métrica, referencia, condiciones y limitación, uno debajo del otro. Marcar «Comparación directa pendiente» si cambian conjunto, unidad o protocolo. Una diferencia entre dos porcentajes de tareas distintas carece de interpretación común.

**Prueba.** Nunca ordenar por una supuesta superioridad entre un AUC de detección de video y un F1 de reconocimiento de nombres. Para dos versiones del mismo informe destacar solo los campos con cambios comprobados.

## 6 · mddog — un índice para leer textos largos

[Publicación](https://www.reddit.com/r/CLI/comments/1xyjvva/mddog_view_markdowns_in_the_terminal_as_if_youre/) · [Repositorio](https://github.com/qu8n/mddog)

Ofrece índice, búsqueda interna y etiquetas para abrir enlaces con el teclado. El autor describe cómo dibuja contenido gráfico en la terminal de macOS.

**Adaptación.** Mantener la compatibilidad con texto plano. En evidencia, saltar al pasaje citado con una tecla y volver exactamente al párrafo anterior. Reservar las gráficas para métricas comparables que además incluyan su valor textual. No exigir soporte de imágenes para leer un paper.

## 7 · Tart — informar la antigüedad de cada dato

[Publicación](https://www.reddit.com/r/CLI/comments/1vs1cid/tart_persistent_dashboards_for_ai_agents/) · [Repositorio](https://github.com/tg1482/tart)

Sus tableros separan la obtención de los datos de la vista y declaran cuándo caduca el contenido.

**Adaptación.** Una pantalla de cobertura debería responder qué canal se consultó, cuándo tuvo éxito, cuántas entradas se descartaron por problemas de extracción y cuándo corresponde volver a intentar. RADAR ya guarda buena parte de esto en stats. Llevarlo al índice evitaría salir del lector. Mantener la actualización limitada a la sesión.

**Caso observado.** Cinco canales válidos y cobertura parcial pueden coexistir. En la muestra se omitieron o duplicaron 1 entrada de MIT y 132 de OpenAI. La hora del último canal actualizado tampoco es la hora de los otros cuatro.

## 8 · Markdown Previewer — hacer que una lectura sobreviva a la terminal

[Listado Top de r/CLI](https://www.reddit.com/r/CLI/top/) · [Repositorio](https://github.com/jarryuser/markdown-previewer)

Su comando abre un documento Markdown en el navegador y actualiza la vista al guardar. Ofrece tamaño de letra y temas.

**Adaptación.** Exportar una selección de guardados a un Markdown local con título, explicación, límite, fecha y enlace canónico. Omitir votos, pesos y rutas personales. Identificar cualquier retiro. Evitar un servidor y el envío automático. Esta opción tiene menos valor diario que la evidencia y la búsqueda.

## Tres recorridos para validar antes de ampliar la interfaz

| Pregunta del lector | Recorrido propuesto | Señal de éxito |
|---|---|---|
| ¿Se puede aplicar a otro caso? | Ficha → Límite → pasaje | Identifica la población estudiada y lo que falta probar |
| ¿Dónde estaba lo del acero? | / → acero → resultado | Encuentra la ficha sin saber autor, idioma ni fecha |
| ¿Son dos confirmaciones? | Evidencia → procedencia | Distingue dos anuncios del mismo paper de dos experimentos |

### Ejemplo con la edición real

En el [trabajo sobre predicción celular](https://arxiv.org/abs/2612.15808), el resumen informa 73,9% de aciertos con las mediciones y 79,3% al añadir una imagen segmentada. La diferencia es de 5,4 puntos porcentuales. Los datos provienen de un embrión. Es fundamental mostrar esa última condición junto al resultado. Las cinco particiones de entrenamiento y prueba no equivalen a cinco embriones. Fuente de la lectura local, resumen de arXiv recuperado por RADAR.

En el [detector de videos](https://arxiv.org/abs/2612.15883), el AUC medio de 87,3% describe la discriminación entre categorías. No permite concluir que se identifican correctamente 87,3 de cada 100 videos en uso real. La interfaz debería explicar qué incertidumbre queda al elegir un umbral.

### Qué probar primero

1. Construir primero los saltos a evidencia disponible y probarlos con una muestra que incluya negaciones y comparadores ausentes. Bloquear cualquier afirmación sin pasaje.
2. Combinar búsqueda local con sugerencias de temas. Probar en 80×24 y 42×16, sin red, con tildes y después de una actualización.
3. Mostrar procedencia y cobertura desde la ficha. Evaluar si el lector puede explicar por qué varios canales no equivalen a varias confirmaciones.
4. Solo después probar comparaciones y exportación. La prioridad depende de si los guardados vuelven a consultarse.

Medir en una sesión voluntaria el tiempo para recuperar una noticia, los errores al interpretar la métrica y los pasos para volver a la portada. No hay mediciones de uso humano todavía. Los votos sirven para personalizar y no miden por sí solos comprensión o fidelidad.
