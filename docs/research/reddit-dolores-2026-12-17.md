# Qué necesita decidir un lector de RADAR

Investigación del 17 de diciembre de 2026 · [Registro de 154 hilos](reddit-muestra-2026-12-17.md)

**Recomendación.** Probar si un lector puede decidir en cinco minutos qué merece probar, qué conviene esperar y qué puede ignorar. Empezar por preservar diferencias que cambian esa decisión. El límite de diez vuelve especialmente costosos tanto los duplicados como la pérdida de una corrección.

## Método y alcance

Busqué experiencias de uso, dudas, críticas y soluciones caseras en siete comunidades. Combiné búsquedas por tema con páginas de r/CLI. Revisé material de 154 publicaciones distintas, con 116 páginas de hilo y 38 casos basados en texto indexado. No leí todas las respuestas. Hay publicaciones antiguas y otras ya incluidas en [la primera pasada](reddit-cli-2026-12-17.md). El conteo es por hilo, no por persona ni por experiencia independiente.

| Comunidad | Hilos | Pregunta de búsqueda | Límite |
|---|---:|---|---|
| r/CLI | 20 | Qué convence a alguien de cambiar de herramienta | Muchos anuncios y analogías. Incluye el post propio de RADAR |
| r/commandline | 20 | Qué hacen para leer, procesar y guardar | Varias respuestas de usuarios avanzados y lectores históricos |
| r/rss | 24 | Qué los satura y qué dejan de leer | Incluye noticias generales |
| r/LocalLLaMA | 23 | Qué falta para saber si un modelo sirve | Alto interés en hardware local |
| r/MachineLearning | 24 | Cómo eligen papers y comprueban resultados | Incentivos académicos particulares |
| r/robotics | 23 | Qué hace creíble una demostración | Opiniones sobre videos, sin peritaje de las imágenes |
| r/ClaudeCode | 20 | Qué cambios interrumpen el trabajo | Un solo ecosistema. Los reportes de consumo y fallos no verifican una regresión |

Los términos de búsqueda incluyeron newsboat, full text, unread, duplicate, feed prioritization, keep up, model reviews, VRAM, reproducibility, teleoperation, sim-to-real, changelog y rollback. Esta selección favorece encontrar fricciones. No permite estimar prevalencia, intención de pago ni demanda de una CLI. Priorizo conductas costosas y repetidas en distintas comunidades por encima de propuestas de autores de herramientas. Las prioridades son hipótesis.

## Decisiones que hoy cuestan trabajo

### 1. ¿Esta otra noticia cambia lo que sabía?

Un lector [pide agrupar coberturas](https://www.reddit.com/r/rss/comments/yqe4zz/), otro [busca combinar noticias del mismo hecho](https://www.reddit.com/r/rss/comments/15h9231/) y otro [pierde blogs poco frecuentes entre fuentes de alto volumen](https://www.reddit.com/r/rss/comments/1ax8zrd/). Una [rutina semanal](https://www.reddit.com/r/rss/comments/1v0qs8b/) consiste en apartar canales ruidosos y marcar el atraso como leído.

RADAR ya limita la concentración de artículos y compara titulares en [explore.py](../../radar/explore.py). Además, compara la portada con la anterior. Una entrada ausente de esa portada puede ser antigua. La mejora sería explicar la diferencia respecto de un antecedente observado, con enlace a ambos. Si solo hay cobertura adicional, conservar sus fuentes en evidencia. Si se corrige una cifra, cambia el tipo de prueba o se retira un resultado, preservar la diferencia. Evitar afirmar que hubo un cambio real cuando dos notas describen pruebas distintas.

**Riesgo reproducido localmente.** En el árbol de trabajo del 17 de diciembre ejecuté la función de [similitud de títulos](../../radar/discovery.py) con textos originales ficticios. Este es un ensayo unitario exploratorio, no una medición sobre noticias ni una prueba de pérdida efectiva de portada.

```python
from radar.discovery import similar
base = "Warehouse robot sorts parcels in controlled trial "
for left, right in [
    ("via teleoperation", "autonomously"),
    ("in simulation", "on physical hardware"),
    ("with human assistance", "without human assistance"),
    ("v1", "v2"),
    ("in simulation", "in simulation"),
    ("with remote supervision", "with remote control"),
]:
    print(similar(base + left, base + right))
# True, True, False, False, True, True
```

El filtro sí distingue v1 de v2 y algunas negaciones. En cambio, la coincidencia de vocabulario puede ocultar diferencias de autonomía o entorno. En la selección de artículos, la comparación se aplica después de la puntuación y junto al límite por fuente. Antes de tocar reglas, crear regresiones originales en ambos idiomas, incluyendo sinónimos, negaciones, citas de terceros, números distintos que no cambian el hallazgo y casos ambiguos. Evaluar por separado errores del filtro, solapamiento, límite por fuente y falta de cupo.

### 2. ¿El resultado se aplica a mi situación?

En modelos locales se pide [declarar cuantización y tamaño](https://www.reddit.com/r/LocalLLaMA/comments/1y2oe1x/). Un usuario que vuelve después de un tiempo [pide orientación para la memoria de su equipo](https://www.reddit.com/r/LocalLLaMA/comments/1xn2jyz/). Otros encuentran [reseñas incompatibles](https://www.reddit.com/r/LocalLLaMA/comments/1slxbx7/). En robótica se discute [cuándo declarar la teleoperación](https://www.reddit.com/r/robotics/comments/1g1sl89/) y [qué ocultan las demostraciones seleccionadas](https://www.reddit.com/r/robotics/comments/1pea59d/). También se pregunta por [la transferencia de simulación a uso real](https://www.reddit.com/r/MachineLearning/comments/1ro7zez/).

[La ficha actual](../../radar/edition.py) ya distingue algunos ensayos de investigación y muestra limitaciones. La función de tipo de prueba omite noticias. Probar una línea situada junto a la afirmación principal, solo cuando afecte su interpretación. Ejemplos ficticios:

- «Medido con 24 GB de VRAM y cuantización Q4. El extracto no indica el contexto.»
- «Prueba física con control remoto. El video no demuestra autonomía.»

Mantener en evidencia el pasaje que justifica cada dato. Si se desconoce, acotar la incertidumbre al texto consultado. Separar hardware empleado de requisito mínimo. El control humano durante el entrenamiento no demuestra intervención durante la prueba. Evitar clasificar videos por apariencia.

### 3. ¿Tengo que hacer algo antes de actualizar?

Un usuario [sufrió interrupciones y luego descubrió una opción que ya existía](https://www.reddit.com/r/ClaudeCode/comments/1qkit7u/). Otro [buscó volver a la versión anterior](https://www.reddit.com/r/ClaudeCode/comments/1x65yuh/). Un tercero [dudó si fallaba el RSS o el boletín había dejado de publicar](https://www.reddit.com/r/ClaudeCode/comments/1y4qanb/). En paralelo, alguien [construyó su propio filtro de novedades](https://www.reddit.com/r/ClaudeCode/comments/1xnrkfd/), señal de esfuerzo que también tiene motivación promocional.

[Mis proyectos](../../radar/projects.py) ya reconoce algunas expresiones de incompatibilidad en títulos y conserva versiones observadas. Probar una ficha con versión afectada, comportamiento que cambió, quién debería revisarlo y referencia oficial. Separar aviso oficial, reporte de usuario y corrección publicada. No recomendar revertir una versión por testimonios. Antes de prometer cobertura, comprobar en el archivo cuántos cambios oficiales de proyectos seguidos llegan a las fuentes actuales. El silencio del canal no implica estabilidad.

### 4. ¿Vale la pena invertir tiempo en reproducir este trabajo?

Un investigador [dedicó una semana a implementar un resultado sin poder repetirlo](https://www.reddit.com/r/MachineLearning/comments/lk03ef/). Hay reclamos por [código prometido que no se encuentra](https://www.reddit.com/r/MachineLearning/comments/qrbkc7/) y por [material incompleto para reproducir el entrenamiento](https://www.reddit.com/r/MachineLearning/comments/1vei12v/).

RADAR ya avisa cuando detecta ciertos anuncios de código en revisiones de arXiv. En la ficha distinguir anuncio, enlace observado y réplica independiente. El enlace por sí solo no demuestra que el repositorio sea ejecutable. Empezar por el texto disponible, sin descargar ni ejecutar código.

### 5. ¿Para qué guardo esto si después no vuelvo?

Un lector describe [la acumulación de guardados que rara vez consulta](https://www.reddit.com/r/rss/comments/1axx2xf/). Otros [archivan lecturas largas](https://www.reddit.com/r/rss/comments/1qq0tea/) o [convierten artículos en Markdown](https://www.reddit.com/r/commandline/comments/16835fc/). Las motivaciones son distintas. Guardar como referencia puede ser un éxito aunque nunca vuelva a abrirse en RADAR.

Probar dentro de Guardados una vista opcional de cambios desde que se guardó. No reinsertar pendientes en Hoy. Antes de construirla, pedir al usuario que encuentre una nota guardada y preguntar qué necesitaba recuperar.

### 6. ¿Por qué sumar otra herramienta?

Ante [un lector por SSH](https://www.reddit.com/r/CLI/comments/1x2151x/) y [un lector de BBC](https://www.reddit.com/r/commandline/comments/1oan40c/), lectores preguntan qué ganan frente a las opciones disponibles. El [comentario en RADAR](https://www.reddit.com/r/CLI/comments/1ylq0m8/) valora el límite y pregunta por el voto. Es una sola respuesta directa. P0 ya explica el voto y P1/P2 permiten reutilizar enlaces y texto. Mostrar en la demo cómo dos fuentes cambian una decisión antes de agregar nuevas opciones de interfaz.

## Validación propuesta antes de invertir en más funciones

1. Preparar dos ediciones comparables de cinco minutos, con datos originales separados del producto. Una usa la ficha actual y la otra destaca el cambio y las condiciones. Mantener el mismo motor y alternar el orden entre participantes.
2. Reclutar inicialmente entre seis y ocho personas que ya sigan herramientas, modelos o investigación. Pedirles que traigan un caso reciente en que perdieron tiempo. Incluir gente que ya usa un lector y gente que abandonó uno.
3. Dar tres tareas sin pistas. Identificar qué cambió, decidir si el resultado aplica al caso propio y localizar el fragmento que respalda la respuesta. Incluir una noticia en la que falte información para decidir.
4. Registrar por hallazgo aciertos, tiempo, aperturas adicionales, afirmaciones sin respaldo, correcciones omitidas y repeticiones. En selección, distinguir filtro editorial, similitud, frecuencia de fuente y cupo. Revisar errores aunque la edición sea más rápida.
5. Ampliar la búsqueda si aparecen decisiones distintas o testimonios contradictorios. Para cambios de herramientas, elegir otra comunidad del mismo perfil antes de extrapolar desde un solo proveedor. Para hábitos reales, observar una semana de uso voluntario sin telemetría por defecto.

No se entrevistó a usuarios ni se midió retención. La comprobación técnica inicial fue la comparación sintética de titulares.

## Seguimiento tras RAD-14 a RAD-18

Con las reglas 4.1.0, el mismo ensayo de seis pares devolvió en orden `False, False, False, False, True, False`. Las tres diferencias antes omitidas se conservan en esta prueba. La comparación de titulares no mide por sí sola la recuperación real de portada.

[Regresiones originales](../../tests/test_decision_context.py) cubren además el agrupamiento al ingresar, la selección con puntuación y admisibilidad controladas, la separación de un grupo previo simulado y la presentación de condiciones y versiones. La identidad explícita prevalece sobre las diferencias de vocabulario. Las comparaciones de versiones solo usan antecedentes locales del mismo trabajo. No se midieron tasas de duplicados, omisiones ni utilidad sobre datos reales.
