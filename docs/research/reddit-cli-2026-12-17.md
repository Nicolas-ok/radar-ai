# RADAR en la terminal · investigación del 17 de diciembre de 2026

**Decisión propuesta.** Conservar la edición finita y probar primero si el lector entiende qué aprende RADAR de un voto. Después, facilitar que pueda llevarse una fuente a su flujo habitual. Ninguna de las dos mejoras requiere cambiar el motor editorial.

## Alcance y calidad de la evidencia

Selección cualitativa de 12 hilos públicos de r/CLI y r/commandline. Busqué RSS, Newsboat, Newsraft, terminal news, full text, offline, clipboard, accessibility, themes y XDG. Priorización por cercanía a RADAR, relatos de primera mano y posibilidad de comprobar el problema localmente. No usé votos de Reddit como medida de demanda. Los enlaces 1, 2 y 10 se consultaron en la página del hilo. En los demás usé texto indexado de Reddit, que puede omitir respuestas. Los anuncios de desarrolladores sirven como contexto competitivo. Una pregunta sobre RADAR aporta evidencia directa de una duda, no de su frecuencia.

La referencia actual es [el funcionamiento de 4.2](../README.md) y el [manual en castellano](../../README.es.md), incluido el trabajo local aún sin confirmar en Git. Usé [la visión histórica](PRODUCT.md) para los criterios de cinco minutos, evidencia y 80×24. No encontré RADAR_MASTER_v2.md en el árbol local. No medí tiempo real de lectura, retención ni calidad de fuentes en vivo.

## Evidencia y decisiones

| Hilo y señal | Qué ofrece hoy RADAR | Qué probar |
|---|---|---|
| 1. [r/CLI · RADAR](https://www.reddit.com/r/CLI/comments/1ylq0m8/). Un lector aprecia el límite de diez y teme que castigar una nota oculte otras del medio. | El voto queda en el hallazgo. La afinidad se distribuye entre temas reconocidos. Preferencias explica el peso y la aplicación a lugares libres. | Mostrar el alcance al votar. Conservar el límite. |
| 2. [r/CLI · Devskim](https://www.reddit.com/r/CLI/comments/1tazvvo/). El autor describe diez pestañas y un lector comparte la dificultad de estar al día. Otro pide heredar el tema de la terminal y respetar XDG. | Portada breve, archivo, NO_COLOR y colores fijos para ciertos estados. | Probar fondos claros y oscuros. Evitar un panel adicional. |
| 3. [r/CLI · Atom1c](https://www.reddit.com/r/CLI/comments/1x2151x/). Un lector ya usa Newsboat o rss2email y pregunta qué ganaría cambiando. | RADAR selecciona y explica novedades. El usuario no tiene que configurar suscripciones. | Mostrar en la primera pantalla de la demo una decisión editorial concreta y cómo consultar el original. |
| 4. [r/commandline · veinte pestañas](https://www.reddit.com/r/commandline/comments/16835fc/). Un lector descarga Markdown para evitar anuncios, videos y consumo de batería. | Ficha y evidencia locales. El original puede requerir navegador. | Ofrecer una salida con título, resumen y enlace que pueda guardar en un archivo. |
| 5. [r/commandline · extractos insuficientes](https://www.reddit.com/r/commandline/comments/ood9ea/). El título y subtítulo obligan a salir del lector. | La evidencia depende del material recibido. | Indicar cuándo solo hay un extracto y qué falta verificar. |
| 6. [r/commandline · búsqueda de fuentes completas](https://www.reddit.com/r/commandline/comments/12lm54c/). Un usuario busca canales técnicos con texto completo. | Fuentes seleccionadas y diagnóstico por canal. | Evaluar por hallazgo si el texto permite decidir qué leer. Evitar confundir canal disponible con evidencia suficiente. |
| 7. [r/commandline · Newsraft sin conexión](https://www.reddit.com/r/commandline/comments/1d9wo4l/). Un lector eligió su herramienta por la lectura offline. Otro quiere abrir en un navegador de texto. | Archivo local y modo offline. Guardar una ficha no garantiza una copia completa del sitio. | Aclarar qué queda accesible al guardar y probarlo sin red. |
| 8. [r/commandline · copiar enlaces](https://www.reddit.com/r/commandline/comments/1g76a4o/). Usuarios intercambian macros para extraer URLs y enviarlas a otras herramientas. | Evidencia muestra URL y la tecla o abre el original en línea. | Exponer enlaces en salida optativa sin depender de portapapeles gráfico. |
| 9. [r/commandline · estado de lectura](https://www.reddit.com/r/commandline/comments/1fygeaa/). Un usuario quiere que abrir el navegador marque leído. | Enter marca lectura. Mirar evidencia o abrir la URL desde la lista son acciones distintas. | Explicar la semántica y evaluar marcado explícito. Un pedido aislado no justifica cambiar el valor predeterminado. |
| 10. [r/commandline · accesibilidad](https://www.reddit.com/r/commandline/comments/1t65rfu/). Debate sobre redibujado, paneles y lectores de pantalla. | La salida redirigida es lineal. NO_COLOR conserva el redibujado interactivo. | Probar acceso lineal explícito con usuarios de lector de pantalla. No se auditó accesibilidad. |
| 11. [r/commandline · archivos en HOME](https://www.reddit.com/r/commandline/comments/1dgenqo/). Usuarios describen trabajo manual para mantener limpio el directorio personal. | RADAR_HOME permite elegir otra ruta. Por defecto usa ~/.radar. | Documentar una invocación con ruta propia. Conservar perfiles existentes y evitar migraciones implícitas. |
| 12. [r/commandline · lector integrado al correo](https://www.reddit.com/r/commandline/comments/1oevogx/). Un usuario prefiere procesar RSS con las herramientas de correo que ya conoce. | Salida por tubería sin reservar cupo ni marcar lecturas. | Verificar que un lector pueda reutilizar la selección sin abandonar sus herramientas. |

## Orden sugerido y criterios de aceptación

### 1. Aclarar el voto en el momento de decidir

En [terminal.py](../../radar/terminal.py) el mensaje actual tras pulsar menos es «Voto irrelevante · d deshacer». En la demo ese voto sobre la primera ficha incide en Robótica. El título resumido en castellano habla de modelos especializados y no menciona robots. La etiqueta puede sorprender incluso si el cálculo es correcto. [preferences.py](../../radar/preferences.py) omite los casos sin tema al calcular afinidad y reparte un voto entre las etiquetas detectadas. [archive.py](../../radar/archive.py) además usa el voto sobre la propia ficha. Conservar ambas distinciones.

- Prototipo de mensaje para un tema y personalización activa — «Menos prioridad para Robótica · d deshacer». En ayuda explicar que el medio conserva su prioridad y que el ajuste afecta próximas vacantes.
- Contemplar múltiples temas, voto sin etiqueta, personalización desactivada, voto repetido, inversión y deshacer. No prometer que el tema desaparecerá. Comprobar castellano e inglés en 80×24.
- Pedir al participante que descarte una nota de una fuente que le gusta. Preguntar qué espera ver mañana y cómo revierte el cambio. Comparar comprensión antes y después, sin explicar previamente la regla.

### 2. Llevarse los enlaces sin perder la edición

[cli.py](../../radar/cli.py) elige la interfaz según la terminal y [reader.py](../../radar/reader.py) genera la salida lineal. La demo redirigida muestra medios sin URL. La ruta interactiva y la salida por tubería pueden tener distinta selección. Definir si se exporta la portada ya vista o una consulta nueva antes de ofrecer la función.

- Empezar con una opción explícita de texto con enlaces. Mantener la salida actual por defecto. Identificar original y alcance del material local. Sin descargas adicionales.
- Probar una fuente HTTPS, una URL ausente, una portada parcial, guardados y perfil offline. Verificar orden, ausencia de controles de terminal y que no cambien votos, lecturas ni cupos. Si se exporta la edición vista, comparar identificadores por idioma y fecha.
- Pedir guardar dos fuentes para leer más tarde sin abrir navegador. Registrar pasos, enlaces recuperados y aperturas involuntarias. Evaluar si basta con texto antes de diseñar JSON o Markdown.

### 3. Comprobar legibilidad y estado

[edition.py](../../radar/edition.py) fija grises para texto secundario y leído. Verificar contraste sobre fondo claro, oscuro y sin color. Probar si se distingue selección, leído y guardado sin depender del color. En [terminal.py](../../radar/terminal.py) la tecla o delega en el navegador sin comprobar el retorno. Simular apertura fallida y ofrecer la URL en evidencia. Mantener lectura y consulta separadas.

### Qué dejar pendiente

No hay evidencia suficiente en esta muestra para ampliar el cupo, crear un agregador RSS configurable, descargar sitios completos, sincronizar perfiles por nube o sumar inferencia por defecto. Ya existen comparación con la última portada, seguimiento de proyectos por frases de títulos, contexto editorial y avisos opcionales. Validar si los usuarios los descubren antes de duplicarlos.

## Comprobación local

Demo sintética sin red, perfil temporal y sesión en memoria a 80×24. La secuencia menos, d, e, b, Enter registró voto negativo, lo revirtió, abrió evidencia sin lectura, volvió a la lista y marcó lectura al abrir la ficha. La salida redirigida mostró seis historias ficticias. Pasaron 19 pruebas de tests.test_briefing, tests.test_projects y tests.test_portada. Ninguna de esas pruebas mide demanda, eficacia con lectores de pantalla o comportamiento del navegador real.
