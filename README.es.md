# RADAR

[English](README.md) · [Cambios](CHANGELOG.md) · [Cómo funciona](docs/README.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md)

**Una selección diaria de IA, robótica y herramientas de programación en tu terminal.** Leé hasta diez noticias, consultá la fuente y votá para afinar las próximas ediciones. Tus preferencias quedan en tu equipo.

![Portada real en castellano del 15 de diciembre de 2026](docs/screenshots/pliego.png)

## Tu mañana en cinco minutos

| Para… | En RADAR |
| --- | --- |
| Ponerte al día | **●** marca lo que se sumó a la portada desde tu última visita y sigue sin leer. Con **↑ ↓** recorrés las vistas previas sin marcar lecturas. |
| Comprobar un resultado | **Enter** abre la ficha y **e** muestra la evidencia. Si cabe la cita completa, la vista previa incluye las condiciones de prueba. La ficha distingue entre código prometido y un enlace al repositorio. |
| Seguir una herramienta | Pulsá **t** al leer y **m** desde Hoy para ver los cambios informados. **◆** señala coincidencias sin leer o actualizadas. |
| Recuperar una nota | **g** la guarda. En Guardados, **↻** indica cambios desde que la guardaste. Desde Hoy, **/** busca en la portada, Guardados y el historial de lectura. **b** limpia la búsqueda. |
| Compartir un hallazgo | **y** copia texto plano con el contexto, los límites, la fecha, la fuente y el enlace original disponibles. Tus votos y el estado de lectura quedan fuera del texto. |
| Afinar próximas ediciones | Votá con **+ / −** para ver qué temas se ven afectados. Con **d** deshacés el último voto o guardado. |

También podés [exportar la selección](#exportar-la-selección) en JSON o Markdown o imprimir solo los enlaces.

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

Para incluir originales de ambos idiomas sin cambiar la interfaz, usá `radar --lang es --bilingual`. Podés guardar `bilingual = true` en `[preferences]`. Los extractos conservan el idioma de la fuente. Se mantienen los filtros y el límite de diez noticias.

Para guardar la preferencia, poné `language = "es"`, `"en"` o `"auto"` en la sección `[preferences]` del archivo `config.toml` de tu perfil (ver [Tu archivo](#tu-archivo)). La opción de la terminal tiene prioridad sobre `RADAR_LANG` y esta variable sobre el archivo. Se conservan votos, guardados, lecturas y citas originales. No hace falta un servicio de traducción.

## Pliego · portada interactiva

Con ↑ y ↓ recorrés el índice sin marcar lecturas. En las portadas con noticias, **Fuente** identifica al medio. En las portadas solo de investigaciones, **Prueba** indica el tipo de evaluación. En terminales amplias también se muestra el tema. Enter abre la ficha y `e` muestra la evidencia original.

Pulsá `y` en la lista, la ficha o Evidencia para copiar la nota con el contexto, los límites y la fuente disponibles. Funciona en macOS y en Linux con wl-copy, xclip o xsel.

Pulsá `/` para buscar por título original, fuente, titular o resumen en la lista actual, sin distinguir mayúsculas ni tildes. Desde Hoy también busca en Guardados y en las notas marcadas como leídas, sin límite de fecha ni duplicados. Enter aplica, Esc cancela y `b` quita la búsqueda. No traduce las consultas. La búsqueda se combina con el filtro `f`.

El encabezado cuenta los canales que respondieron. Si alguno falla, muestra la proporción disponible. Puede haber entradas duplicadas, incompletas o recortadas. Pulsá `s` para ver los motivos. Si falla una sincronización completa, se conserva el diagnóstico local durante la espera de 15 minutos y hasta la siguiente consulta exitosa.

Enter abre la ficha y marca la lectura. Con **u** alternás entre leída y sin leer desde la lista, la ficha o la evidencia. Si hay un aviso de código pendiente, marcar como leída también lo confirma. Volver a marcar sin leer no reactiva el aviso. Desde la lista podés pulsar `e` para ver el respaldo sin marcar lectura. `Esc` o `b` vuelve al punto anterior. Tab abre el índice de secciones. Elegí con las flechas y Enter o pulsá un número. Con `?` consultás las teclas y las marcas de estado. Usá `NO_COLOR=1 radar` para leer sin estilos. Al redirigir la salida, RADAR conserva la vista de texto plano.

1. Hoy
2. Últimos siete días
3. Guardados
4. En seguimiento
5. Mis preferencias

Si una versión posterior numerada de arXiv anuncia código en el resumen con un enlace nuevo a GitHub o GitLab, un paper que leíste puede volver dentro del cupo de diez. Abrilo para ver el enlace y marcar el aviso como visto. La ficha y Evidencia distinguen entre la intención de publicar código y un enlace aportado por los autores. Una promesa por sí sola no genera avisos. RADAR reconoce frases habituales en inglés. No monitorea ni verifica repositorios.

Con **+** o **−** subís o bajás la prioridad de los temas de una noticia. El voto se reparte entre los temas reconocidos y la fuente mantiene su peso. La afinidad cambia al votar y se usa en la próxima selección, que puede ocurrir hoy. Los lugares ya fijados se conservan. Si RADAR no reconoce el tema o la personalización está desactivada, registra el voto sin ajustar la afinidad. Con **i** consultás los temas y el criterio editorial. Con **d** deshacés el último voto o guardado.

En preferencias, `a` alterna los avisos, `r` la actualización automática y `c` el título original en la vista previa amplia. Se guardan en `lector.json` dentro del perfil. En demo son temporales. Los pesos de tus temas reflejan tus votos.

En portada, `r` consulta las fuentes pendientes. Con actualización automática, el lector comprueba los vencimientos cada minuto mientras está abierto. Respeta los intervalos por fuente y puede reordenar la selección provisional al recibir noticias. Con modelo local, volvé a entrar a Hoy para asignar vacantes. Al cambiar el día, Tab y 1 abre la nueva edición.

Los avisos vienen apagados. Con el lector abierto y conectado, un hallazgo nuevo entre los tres primeros candidatos con afinidad positiva y al menos 15 puntos editoriales activa un aviso en pantalla y solicita una notificación local de macOS o de Linux mediante `notify-send`. Si el comando falla, se intenta emitir un aviso sonoro en la terminal. La entrega depende de los permisos del sistema. La notificación no incluye el tema ni el título. No se instala ningún servicio.


En Guardados, ↻ indica cambios desde que guardaste la nota. Seleccionala para ver la diferencia. Para publicaciones con versión, se indica un cambio de versión o un retiro. Los guardados anteriores a esta mejora conservan su lugar sin una comparación retroactiva.

La portada compara la selección con la última que abriste en el mismo idioma. ● señala las entradas que no estaban en esa portada y siguen sin leer, aunque sean de la semana. Cuando hay espacio, la vista previa muestra el contexto editorial sin repetir el resumen. En Mis proyectos, las flechas unen hasta tres versiones observadas de un mismo trabajo.

## Qué cambió y cómo se probó

Cuando RADAR observa una revisión del mismo trabajo o de la misma URL sin otro identificador, la ficha señala si cambió la versión, el título o el texto. Con **e** podés revisar el antecedente y la primera diferencia de texto. Una edición del texto no implica que haya cambiado el resultado.

En algunas pruebas RADAR destaca una frase original sobre el hardware, la cuantización, el entorno o el control del robot. La cita describe lo que informa la fuente. No establece requisitos mínimos ni verifica un video. Si falta la cita, el lector no identificó una condición con suficiente claridad. JSON incluye los campos opcionales `revision` y `conditions`.

Las reglas editoriales 4.7.0 mantienen las cifras junto a la tarea, la referencia y las condiciones de prueba cuando las reconocen. Distinguen mediciones de proyecciones. La [validación editorial](docs/research/validacion-rad52-57.md) detalla qué se recuperó y los límites de la evaluación.

Las reglas de agrupación distinguen más diferencias de versión, medición y tipo de prueba antes de agrupar notas parecidas. Se conservan las decisiones anteriores. Si un grupo se separa, la lectura, el voto y el guardado quedan en la rama que conserva la clave original. El filtro editorial y el límite de diez siguen vigentes.

## Seguí proyectos

Abrí una noticia con Enter y pulsá `t` para seguir el nombre sugerido debajo del título. Otra pulsación deja de seguirlo. Si la sugerencia no coincide con el proyecto, usá ← y → (o `[` y `]`) para elegir otra frase del título original.

Desde la portada, pulsá `m` para ver tus proyectos. Usá `+` para seguir o `-` para quitar, escribí el nombre y confirmá con Enter. Volvé con `b`. ◆ indica una coincidencia sin leer o actualizada y ◇ una leída. Si hay espacio, la vista previa muestra cambios, afinidad y sugerencias según la información disponible.

Cuando el extracto de una herramienta que seguís describe un cambio, Mis proyectos muestra la frase original junto al tipo de novedad. Las vistas previas se distinguen de las funciones disponibles. Seguir un proyecto no altera el orden de portada.

Con `radar watch "Mi proyecto"` guardás un nombre localmente. Consultá `radar projects` y usá `radar unwatch "Mi proyecto"` para quitarlo. Estos comandos leen el archivo sin sincronizar. Usá `radar sync` para actualizarlo.

El informe busca frases completas en títulos originales de hallazgos aprobados o retirados publicados en los últimos 30 días. No cambia tus votos ni la portada. En el informe y el detalle, algunas expresiones en castellano o inglés sobre compatibilidad, reportes de fallos, correcciones, nuevas funciones y anuncios de código sugieren qué revisar o probar. Son pistas automáticas y pueden equivocarse. RADAR no ejecuta las herramientas.

## Texto plano y enlaces

```sh
radar --plain
radar saved --links
radar --offline --plain --links > edicion.txt
```

`--plain` imprime la selección y termina, incluso en una terminal interactiva. `--links` imprime una URL original por línea y omite las que faltan o no son válidas. Juntas, las dos opciones incluyen el enlace debajo de cada nota o indican que falta. Funcionan con Hoy, `week`, `saved`, `follow` y `demo`. La demo usa enlaces ficticios.

Se usa la selección de la consulta actual, que puede diferir de la última portada abierta. La consulta no reserva lugares ni marca lecturas. Con `--offline` solo usa el archivo local.

En la portada, la selección invierte los colores de tu terminal. `NO_COLOR=1` conserva la navegación sin estilos. Con **e** podés distinguir si el canal solo entregó un título o si hay texto, que puede ser un extracto. Guardar una nota no descarga el sitio completo. Si **o** no logra abrir el navegador, RADAR muestra la evidencia para que puedas copiar el enlace. Con **b** volvés al punto anterior.

## Exportar la selección

```sh
radar --offline --format markdown > edicion.md
radar --offline saved --format json > guardados.json
radar --offline saved --format markdown --include-text > lectura.md
```

Usá `--format` en lugar de `--plain` o `--links` en Hoy, `week`, `saved`, `follow` o `demo`. La selección se calcula al consultar. Markdown conserva el contexto y las limitaciones disponibles. JSON incluye `schema_version`, idioma, vista, indicador de demo y la lista ordenada `stories`. Sin resultados devuelve una lista vacía. No se incluyen votos ni identificadores del perfil.

`--include-text` agrega el texto disponible de la fuente principal. En JSON, `source_text` vale `null` si solo hay título. El contenido puede estar recortado. Para leer sin red, usá también `--offline`. [Evaluación de lectura local](docs/research/lectura-offline.md).

## Tu archivo

`RADAR_HOME` tiene prioridad y reúne configuración y datos. Si no está definido, RADAR conserva los perfiles existentes en `~/.radar`. Para perfiles nuevos con `XDG_CONFIG_HOME` o `XDG_DATA_HOME` absolutos, guarda `config.toml` en `$XDG_CONFIG_HOME/radar` y la base y el estado del lector en `$XDG_DATA_HOME/radar`. Si falta una ruta, usa `~/.config/radar` o `~/.local/share/radar`, respectivamente. Sin XDG ni perfil previo, usa `~/.radar`. No mueve archivos.

`radar --offline` abre el archivo local. `radar stats` muestra la selección y tus votos. Usá `radar why ID` para investigar una decisión. Las fuentes públicas reciben consultas de red. El lector predeterminado funciona sin claves ni modelos. Los originales conservan su idioma y la cantidad de noticias varía entre idiomas. Verificá las afirmaciones con **e**.

Antes de actualizar, cerrá RADAR y copiá las carpetas de datos y configuración de tu perfil. Al abrir una base anterior, RADAR la migra al esquema 10. Conservá esa copia para volver a una versión anterior. Usá `pipx upgrade radar-lector` para actualizar y `pipx uninstall radar-lector` para desinstalar. Tu perfil se conserva.

[Manual histórico](docs/research/manual-es.md) · [Licencia AGPL-3.0-only](LICENSE)
