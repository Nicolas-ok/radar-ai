# RADAR

[English](README.md) · [Cambios](CHANGELOG.md) · [Cómo funciona](docs/README.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md)

**Una selección diaria de IA, robótica y herramientas de programación en tu terminal.** Leé hasta diez noticias, consultá la fuente y votá para afinar las próximas ediciones. Tus preferencias quedan en tu equipo.

![Portada real en castellano del 15 de diciembre de 2026](docs/screenshots/pliego.png)

## Probalo sin crear un perfil

Necesitás macOS o Linux, Python 3.11 o posterior, Git y [pipx](https://pipx.pypa.io/). La instalación requiere conexión. La demo usa seis historias ficticias en memoria y funciona sin red.

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar --lang es demo
```

Probá **↓** para elegir, **g** para guardar, **Enter** para leer y **q** para salir. Al cerrar la demo se descartan los cambios.

<details>
<summary>Ver la demo con teclado</summary>

![Selección, guardado y lectura en la terminal](docs/screenshots/demo-es.gif)
</details>

## Instalación

```sh
pipx install git+https://github.com/Nicolas-ok/radar-ai.git
radar
```

La primera consulta puede tardar unos minutos. Pulsá **s** para revisar los canales. Después podés leer el archivo local mientras se actualiza la selección. Si hay pocas noticias que pasen el filtro, la edición será corta o quedará vacía. Usá `radar week` para ampliar la búsqueda.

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

Si una versión posterior numerada de arXiv anuncia código en el resumen con un enlace nuevo a GitHub o GitLab, un paper que leíste puede volver dentro del cupo de diez. Abrilo para ver el enlace y marcar el aviso como visto. RADAR reconoce frases habituales en inglés. No monitorea ni verifica repositorios.

En preferencias, `a` alterna los avisos, `r` la actualización automática y `c` el título original en la vista previa amplia. Se guardan en `lector.json` dentro del perfil. En demo son temporales. Los pesos de tus temas reflejan tus votos.

En portada, `r` consulta las fuentes pendientes. Con actualización automática, el lector comprueba los vencimientos cada minuto mientras está abierto. Respeta los intervalos por fuente y puede reordenar la selección provisional al recibir noticias. Con modelo local, volvé a entrar a Hoy para asignar vacantes. Al cambiar el día, Tab y 1 abre la nueva edición.

Los avisos vienen apagados. Con el lector abierto y conectado, un hallazgo nuevo entre los tres primeros candidatos con afinidad positiva y al menos 15 puntos editoriales activa un aviso en pantalla y solicita una notificación local de macOS o de Linux mediante `notify-send`. Si el comando falla, se intenta emitir un aviso sonoro en la terminal. La entrega depende de los permisos del sistema. La notificación no incluye el tema ni el título. No se instala ningún servicio.


## Tu archivo

`radar --offline` abre el archivo local. `radar stats` muestra la selección y tus votos. Usá `radar why ID` para investigar una decisión. Las fuentes públicas reciben consultas de red. El lector predeterminado funciona sin claves ni modelos. Los originales conservan su idioma y la cantidad de noticias varía entre idiomas. Verificá las afirmaciones con **e**.

Antes de actualizar, cerrá RADAR y copiá `~/.radar` o `$RADAR_HOME`. La versión 4.2 migra la base al abrirla. Conservá esa copia para volver a una versión anterior. Usá `pipx upgrade radar-lector` para actualizar y `pipx uninstall radar-lector` para desinstalar. Tu perfil se conserva.

[Manual histórico](docs/research/manual-es.md) · [Licencia AGPL-3.0-only](LICENSE)
