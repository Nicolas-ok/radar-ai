# RADAR

RADAR es un lector de noticias sobre inteligencia artificial, robótica y herramientas de desarrollo para la terminal de macOS y Linux. Agrupa publicaciones sobre el mismo hallazgo, evalúa la evidencia y arma una portada de hasta diez noticias en castellano o inglés. Tus votos y lecturas quedan en un perfil local. El modo base funciona sin modelos ni servicios pagos.

[English guide](README.md) · [Seguridad](SECURITY.md) · [Cómo se elige una noticia](flujo-portada.svg) · [Arquitectura](ARCHITECTURE.md) · [Resultados y límites](VALIDATION.md) · [Evaluación editorial](docs/editorial-english.md) · [Cómo contribuir](CONTRIBUTING.md) · [AGPL-3.0](LICENSE)

![Portada de RADAR en castellano con una noticia de Xataka sobre Gemini Agent](docs/pliego.png)

*15 de diciembre de 2026 · Captura de la salida de RADAR. La portada puede quedar corta si pocas noticias superan el filtro en el idioma elegido.*

<details>
<summary>Ver la misma edición en inglés y en una terminal de 80 columnas</summary>

![Dos noticias del día y cuatro de la semana en inglés](docs/pliego-en.png)

![Vista compacta de 80 × 24 con la fuente de cada noticia](docs/pliego-compact.png)

</details>

## Primera lectura

Con Git, Python 3.11 o posterior y [pipx](https://pipx.pypa.io/), podés probar la demo en un entorno aislado.

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar demo
```

La instalación necesita conexión. La demo funciona sin red. Bajá hasta la historia del robot, pulsá Enter para leerla y después `e` para comprobar el pasaje original. Las tres investigaciones son ficticias. Los votos de la demo se descartan al salir.

![Ficha ficticia sobre un robot evaluado en simulación](docs/demo.png)

Para instalarlo de forma permanente con pipx, usá `pipx install git+https://github.com/Nicolas-ok/radar-ai.git` y después `radar`.

Si usás el entorno virtual de abajo, ejecutá `python -m radar`. Para una prueba sin conexión ni cambios en tu historial, ejecutá `python -m radar demo`. Con `python -m radar --version` podés distinguir la versión del programa de las reglas editoriales.

## Instalación con entorno virtual

Necesitás Git y Python 3.11 o posterior. La demo usa datos ficticios en memoria. El último comando abre la portada real y consulta las fuentes públicas.

```sh
git clone https://github.com/Nicolas-ok/radar-ai.git
cd radar-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
radar demo
radar
```

En una terminal nueva, activá el entorno desde la carpeta del proyecto con `source .venv/bin/activate`. También podés ejecutar `.venv/bin/radar --offline` para leer el archivo local sin consultar las fuentes.

## Idioma

RADAR usa castellano si la terminal está en español e inglés en los demás casos. Toma el primer valor no vacío de `LC_ALL`, `LC_MESSAGES` y `LANG`. Para cambiar por una sesión, usá `python -m radar --lang es` o `python -m radar --lang en`. Con `--lang auto` volvés al idioma de la terminal para esa sesión.

Para guardar la preferencia, poné `language = "es"`, `"en"` o `"auto"` en la sección `[preferences]` de `~/.radar/config.toml` (o `$RADAR_HOME/config.toml`). La opción de la terminal tiene prioridad sobre `RADAR_LANG` y esta variable sobre el archivo. Se conservan votos, guardados, lecturas y citas originales. No hace falta un servicio de traducción.

## Pliego · portada interactiva

Con ↑ y ↓ recorrés el índice sin marcar lecturas. En las portadas con noticias, **Fuente** identifica al medio. En las portadas solo de investigaciones, **Prueba** indica el tipo de evaluación. En terminales amplias también se muestra el tema. Enter abre la ficha y `e` muestra la evidencia original.

Pulsá `/` para buscar por título original, fuente, titular o resumen en la lista actual, sin distinguir mayúsculas ni tildes. Enter aplica, Esc cancela y `b` quita la búsqueda. No traduce las consultas. La búsqueda se combina con el filtro `f`.

El encabezado cuenta los canales que respondieron. Si alguno falla, muestra la proporción disponible. Puede haber entradas duplicadas, incompletas o recortadas. Pulsá `s` para ver los motivos. Si falla una sincronización completa, se conserva el diagnóstico local durante la espera de 15 minutos y hasta la siguiente consulta exitosa.

Enter abre la ficha y marca la lectura. Desde la lista podés pulsar `e` para ver el respaldo sin marcar lectura. `Esc` o `b` vuelve al punto anterior. Tab abre el índice de secciones. Elegí con las flechas y Enter o pulsá un número. Con `?` consultás las teclas y las marcas de estado. Usá `NO_COLOR=1 radar` para leer sin estilos. Al redirigir la salida, RADAR conserva la vista de texto plano.

1. Hoy
2. Últimos siete días
3. Guardados
4. En seguimiento
5. Mis preferencias

En preferencias, `a` alterna los avisos, `r` la actualización automática y `c` el título original en la vista previa amplia. Se guardan en `lector.json` dentro del perfil. En demo son temporales. Los pesos de tus temas reflejan tus votos.

En portada, `r` consulta las fuentes pendientes. Con actualización automática, el lector comprueba los vencimientos cada minuto mientras está abierto. Respeta los intervalos por fuente y puede reordenar la selección provisional al recibir noticias. Con modelo local, volvé a entrar a Hoy para asignar vacantes. Al cambiar el día, Tab y 1 abre la nueva edición.

Los avisos vienen apagados. Con el lector abierto y conectado, un hallazgo nuevo entre los tres primeros candidatos con afinidad positiva y al menos 15 puntos editoriales activa un aviso en pantalla y solicita una notificación local de macOS o de Linux mediante `notify-send`. Si el comando falla, se intenta emitir un aviso sonoro en la terminal. La entrega depende de los permisos del sistema. La notificación no incluye el tema ni el título. No se instala ningún servicio.

## Lectura

La primera apertura consulta las fuentes y crea `~/.radar/config.toml` y `radar.sqlite3`. Cambiá la carpeta con `RADAR_HOME`. La demo vive en memoria. Con caché, una actualización pendiente puede completar vacantes en la próxima apertura. Sin terminal interactiva se imprime una vista previa sin fijar lugares.

- La edición reúne hasta diez historias que pasan el filtro. En 80×24 se muestran diez por página. Si faltan novedades se separan recomendaciones de la semana, sin consumir cupo. En pantallas chicas `n` avanza, `p` vuelve y `1–9` o `0` (décima) abre la ficha de la página visible y marca lectura. `j/k` cambia la fila. `b` vuelve. `e` muestra evidencia. `o` abre el sitio original.
- `g` guarda o quita. `+` y `-` votan. `d` deshace. `?` muestra ayuda. `q` sale.
- `radar sync` consulta solo los canales pendientes. `radar --offline` evita conexiones. `radar week`, `radar saved` y `radar follow` recuperan la semana, guardados y seguimientos.
- Después de una semana, revisá `radar stats`, usá `radar why ID` con una muestra de descartes y contrastá los pasajes con la fuente. Revisá también los aptos sin cupo en `radar week`. Los votos quedan en el perfil.

`f` alterna todas, sin leer, con afinidad y otros temas. `i` explica los criterios y el ajuste al elegir. El segundo canal de arXiv amplía la cobertura a visión, lenguaje, sistemas, interacción, física aplicada, materiales y biología cuantitativa. Para desactivarlo usá `arxiv_apps = false` en la sección de fuentes.

## Aprendizaje con tus votos

La personalización viene activa. Cada `+` o `-` cambia el peso de temas afines en las próximas vacantes. Votar de nuevo reemplaza el voto anterior. Con `d` podés deshacer el último cambio en la sesión. Las posiciones ya fijadas quedan intactas. La semana mantiene el orden editorial y permite recuperar los trabajos que se quedaron sin lugar.

Usá `python -m radar stats` para ver qué temas reconoció y `python -m radar why ID` para ver el ajuste aplicado al elegir una historia. Todo se calcula en tu Mac sin usar un modelo. Para desactivar la personalización sin perder los votos, agregá o editá esta sección en el archivo de configuración del perfil.

```toml
[preferences]
personalize = false
```

## Fuentes y modelo

En `[sources]` podés desactivar con `false` los canales [arXiv](https://info.arxiv.org/help/rss.html), [MIT News](https://news.mit.edu/topic/artificial-intelligence2), [OpenAI](https://openai.com/news/) y [DeepMind](https://deepmind.google/blog/). MIT aporta contexto secundario. El intervalo es de tres horas, doce para arXiv. La cobertura puede ser parcial aunque respondan todos los canales. Para verificar sin tocar el historial usá `RADAR_HOME="$(mktemp -d)" radar sync`.

El modo inicial funciona sin modelo. Para comparar dos redacciones de una misma noticia, instalá Ollama y descargá una vez el modelo con `ollama pull qwen3:4b-instruct`.

```sh
python -m radar --ollama
```

Abrí una noticia y pulsá **a**. Podés seguir leyendo mientras se prepara el borrador. Otra **a** vuelve a Pliego y **e** muestra los pasajes. El modelo propone el título y el primer párrafo. Las aplicaciones, las limitaciones, la selección y el orden siguen a cargo de RADAR. La versión alternativa puede contener errores incluso si supera los controles de citas y cifras.

Esta opción usa el modelo configurado o Qwen3 4B Instruct si el campo está vacío. Reutiliza el servidor local o inicia uno en la interfaz local sin nube y lo cierra al salir. Solo pide una redacción al pulsar **a**. Conserva el cupo diario de intentos, con un plazo de 120 segundos y un contexto de entrada de al menos 8192 tokens. Con `--offline` solo consulta borradores ya guardados. Si falla, sigue disponible la noticia base.

Para configurar el modo automático de forma permanente, editá la sección existente.

```toml
[ollama]
mode = "auto"
model = ""
revision = "1"
port = 11434
timeout = 10
reviews = 5
drafts = 5
input_tokens = 4096
review_output = 96
draft_output = 500
```

Poné el nombre local exacto en `model`. Cambiá `revision` si reemplazás el modelo bajo el mismo nombre. `auto` activa redacción cuando hay modelo. También podés elegir `base`, `redaccion` o `hibrido`. Este último es experimental. Los presupuestos diarios de intentos por etapa son independientes de los límites por pedido. Sin modelo, la portada usa fichas generadas por reglas. Cuando falta una comparación interpretable, la ficha remite al original. Pulsá el número de la ficha y luego `e` para contrastar los pasajes y el enlace. No hay descargas automáticas.

## Pruebas y comparación

```sh
python -m unittest discover
ruff check .
radar compare
```

Ruff es opcional para desarrollo. Instalalo en el entorno con `python -m pip install ruff`. `python -m radar evaluate` lee JSON por stdin y devuelve la selección base sin estado ni red.

La comparación usa lotes sintéticos separados y perfiles temporales. Con modelo configurado ejecuta los tres modos y puede consumir cómputo local fuera del presupuesto personal. Sin modelo solo mide la base. En la carpeta indicada, completá los campos nulos de `revision.json` con `true` o `false` sin mirar la clave. Dejá en null lo desconocido. Usá `radar score RUTA` y después consultá `metricas.json` y `clave.json`. No extrapoles esas cifras a noticias reales.

## Automatización optativa y desinstalación

El ejemplo de launchd no está instalado. Para activarlo cada tres horas, ejecutá el primer bloque desde la raíz del proyecto. El ejemplo usa la ruta del entorno local. Los dos últimos lo desactivan y conservan una copia.

```sh
mkdir -p "$HOME/Library/LaunchAgents"
job="$HOME/Library/LaunchAgents/local.radar.sync.plist"
if [ ! -e "$job" ]; then
  plutil -replace ProgramArguments.0 -string "$PWD/.venv/bin/radar" -o "$job" examples/local.radar.sync.plist &&
    launchctl bootstrap "gui/$(id -u)" "$job"
fi
```

```sh

launchctl bootout "gui/$(id -u)" "$job"
mv -n "$job" "$job.disabled"
```

Para desinstalar, quitá la tarea si la activaste, cerrá RADAR, respaldá la carpeta completa del perfil y ejecutá `.venv/bin/python -m pip uninstall radar-lector`. El perfil queda intacto.

## Leer un hallazgo

En las noticias con explicación, Enter separa el hallazgo, su importancia, un uso posible y el límite del estudio. Pulsá `e` para ver cómo se interpreta una medida técnica y consultar los fragmentos originales. Las explicaciones locales cubren patrones reconocidos. Si falta evidencia, RADAR conserva el extracto sin inventar una aplicación.

### Lectura en Pliego

Con el perfil inicial, `python -m radar` redacta localmente mediante reglas. En la lectura de una noticia, **c** marca «No se entiende». Otra **c** retira la marca. Los votos **+** y **-** siguen ajustando los temas por separado.

Cuando hay una variante disponible, la marca activa una explicación alternativa para comparaciones del mismo indicador y formato. Las fichas previas con título corto pueden usarlo como alternativa. Si solo hay un extracto, se registra la marca sin inventar otra versión. Desactivar la personalización impide aplicar estas preferencias.

Si una comparación no se interpreta con suficiente confianza, queda en `python -m radar week` durante su vigencia. Las posiciones ya fijadas se conservan. `python -m radar stats` distingue falta de cupo y falta de redacción.

### MiniLM opcional

Con `semantic = true` bajo `[preferences]` en el perfil, Pliego puede mostrar **Tema sugerido · MiniLM** al leer una ficha. Se limita a las fichas aptas o en seguimiento donde las reglas no resolvieron la tarea. El texto procede del catálogo editorial. No modifica resultados, votos ni asignaciones de portada. Para desactivarlo cambiá el valor a `false`. Sin configuración, en la demo y con `--offline` no se realiza inferencia semántica.

La terminal procesa la página visible en segundo plano. El proceso aislado lee solo títulos y comienzos de resúmenes por entrada estándar. No se descargan archivos automáticamente. El resultado se conserva durante la sesión, asociado a la versión completa de la decisión. Si faltan componentes o el proceso falla se conserva la lectura habitual. `python -m radar stats` indica la presencia de los archivos, sin probar la inferencia.

Para reproducir la instalación evaluada en macOS Intel con Python 3.9 se usa un entorno separado. El lector principal sigue en Python 3.14. El modelo [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) tiene licencia Apache 2.0. El proceso comprueba los dos hashes SHA-256 antes de cargar los datos.

```sh
dest="$HOME/.local/share/radar/minilm-v1"
mkdir -p "$dest"
/usr/bin/python3 -m venv "$dest/env"
"$dest/env/bin/pip" install --only-binary=:all: onnxruntime==1.19.2 tokenizers==0.20.3 numpy==1.26.4
source_url=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
curl -fL "$source_url/tokenizer.json" -o "$dest/all-MiniLM-L6-v2.tok"
curl -fL "$source_url/onnx/model_quint8_avx2.onnx" -o "$dest/all-MiniLM-L6-v2.onnx"
```

### Cobertura de OpenAlex

Las consultas anónimas pueden recibir HTTP 429. Si tenés una [clave de OpenAlex](https://help.openalex.org/api/authentication/), definí `OPENALEX_API_KEY` en el entorno antes de iniciar RADAR. La clave se envía a OpenAlex en el encabezado de autorización. Evitá compartirla en informes de errores.

Si el límite persiste, RADAR pausa las demás búsquedas de OpenAlex durante al menos 15 minutos y respeta esperas mayores indicadas por el servicio. Los otros canales siguen funcionando. Pulsá `s` para ver el detalle. La edición usa la hora de Buenos Aires. Windows todavía no está soportado.

### Piloto de fuentes científicas

Ejecutá `python -m radar pilot` para consultar tres búsquedas de OpenAlex
(materiales, robótica y eficiencia), PubMed, IEEE Spectrum (IA y robótica),
Berkeley AI Research y Microsoft Research. Usá `python -m radar pilot --offline`
para volver a leer la muestra local. El piloto se ejecuta a pedido y respeta los
intervalos de cada canal. No hay tareas programadas ni activación automática.

El piloto conserva en `RADAR_HOME/pilot` sus propias publicaciones, decisiones,
comprobaciones de Crossref y el último recuento diario UTC por versión de reglas.
Cuenta los días con consultas de las últimas dos semanas, incluidos intentos
parciales. No sumes los recuentos diarios porque se solapan las ventanas de 72 horas.
Para fechas bibliográficas sin hora se toma medianoche UTC. Las búsquedas devuelven
hasta 100 resultados por consulta. Un artículo indexado puede carecer de revisión
por pares. Crossref compara título e identificador de hasta tres candidatos por
actualización. Esa coincidencia solo identifica el trabajo.

El archivo principal se consulta en modo lectura para excluir posibles duplicados
por título normalizado o identificador. El piloto utiliza los filtros de Pliego
sin votos ni cupos. Una ficha completa necesita una explicación de utilidad
y superar el control editorial. Las notas de prensa solas quedan fuera.
Los perfiles temporales vacíos carecen de historial para comparar.

La portada selecciona notas según el idioma declarado por el canal. La semana conserva originales en ambos idiomas. En el primer inicio pueden aparecer notas revisadas mientras terminan las demás consultas. Se priorizan las últimas 48 horas, las historias sin leer y los temas de tus votos, con un máximo de dos notas por medio periodístico. Si The Robot Report responde con HTTP 403, RADAR consulta la copia pública del RSS en Feedly y avisa en Fuentes. Solo envía la URL pública del canal. Para desactivar canales, poné `xataka_ai`, `xataka_robots`, `robot_report` o `willison` en `false` dentro de `[sources]`.

Los 23 canales están activos de forma predeterminada en Pliego. Para desactivar
uno, asignale `false` en `[sources]` de `config.toml`. Las claves nuevas son
`materials`, `robotics`, `efficiency`, `pubmed`, `ieee_ai`, `ieee_robot`,
`bair` y `msr`. Se mantienen los votos y el límite diario de diez historias.
La consulta complementaria de Crossref pertenece al piloto.

### Primera visita

Con el motor base y la actualización automática activa, la primera consulta
se ejecuta en segundo plano. Pulsá `?` para explorar los atajos o `s` para
consultar los canales sin salir del lector. `b` vuelve a la portada.
Los artículos se muestran cuando termina la revisión. La cantidad depende de
las fuentes disponibles y del filtro editorial, con un máximo de diez.

Usá `f` para filtrar y `b` para quitar el filtro. Al volver de una lectura,
«Sin leer» se actualiza. `g` guarda, `+` o `-` votan y `d` deshace el último
guardado o voto de esta sesión. Para explorar sin red y sin archivo previo,
ejecutá `python -m radar demo` con datos ficticios.

### Cómo completa Pliego una edición corta

«Hoy» conserva la ventana de 72 horas. «De la semana» completa hasta diez
lugares con historias de los últimos siete días. Prioriza las que todavía no
leíste, considera tu afinidad y excluye las que votaste en contra.

Si faltan historias tras una actualización válida de arXiv, se consulta su
archivo público con las categorías del canal habilitado, hasta 500 registros
por canal. Se conservan las fechas originales y solo se incorporan primeras
versiones identificadas. Una incorporación de más de 72 horas necesita
resumen, evidencia, aplicación y límites para completar la portada. No ocupa
un cupo de hoy. Pulsá s para ver el detalle de la consulta.

## Licencia

[GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`).
