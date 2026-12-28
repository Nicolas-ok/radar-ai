# RADAR

[English](README.md) · [Guía de uso](docs/guide.es.md) · [Versiones](https://github.com/Nicolas-ok/radar-ai/releases)

**Ponete al día con la IA sin perderte en el feed.**

Descubrí cómo usa la gente la IA en el trabajo, qué herramientas vale la pena probar y qué investigaciones seguir. RADAR consulta 35 fuentes públicas y elige **hasta 10 noticias por día** para leer en tu terminal. Algunos días vas a encontrar tres.

La selección se hace en tu equipo, sin cuentas ni claves de API. Podés activar la [traducción al castellano con Qwen](docs/guide.es.md#traducción-local).

![RADAR destaca usos de IA, ajusta la prioridad de un tema tras un voto y muestra la fuente antes de guardar una nota](docs/screenshots/radar-4.5-reddit.gif)

## Probalo sin crear un perfil

Necesitás macOS o Linux, Python 3.11 o posterior, Git y [pipx](https://pipx.pypa.io/).

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar --lang es demo
```

La primera descarga requiere conexión. La demo funciona sin red con seis historias ficticias. Usá las flechas para recorrerlas, Enter para leer y `q` para salir. Al cerrar la demo se descartan los cambios.

## Instalación

```sh
pipx install git+https://github.com/Nicolas-ok/radar-ai.git
radar --lang es
```

La primera actualización puede tardar unos minutos. Pulsá `s` para ver qué fuentes respondieron. Después podés leer el archivo local mientras RADAR busca novedades.

## Cómo leer la edición

**●** marca las noticias que se sumaron a la portada desde tu última visita y siguen sin leer. Tus votos ajustan la prioridad de los temas en las próximas selecciones. Si votás en contra de una nota, el medio conserva su peso.

| Tecla | Acción |
| --- | --- |
| `e` / `o` | Consultá la evidencia o abrí el original |
| `+` / `-` | Votá y fijate qué temas afecta tu voto |
| `g` / `Tab` | Guardá una nota o recorré las secciones. En Guardados, ↻ señala cambios desde que la guardaste |
| `/` | Buscá en la lista. Desde Hoy también encontrás notas guardadas y leídas |
| `t` / `m` | Seguí una herramienta al leer o consultá tus proyectos desde Hoy |
| `y` | Copiá la nota con su fuente, el contexto y los límites disponibles |
| `b` / `?` | Volvé o consultá todos los atajos |

## Desde la terminal

```sh
radar week                     # Recorré los últimos siete días
radar --offline                # Leé sin actualizar las fuentes
radar saved --links            # Listá los enlaces guardados
radar --offline --format json  # Exportá la selección actual
```

RADAR conserva tus votos, tu historial de lectura y tus notas guardadas en una base SQLite local. Las fuentes públicas reciben consultas cuando actualizás la edición. El lector predeterminado funciona sin cuenta, clave de API ni modelo de lenguaje.

[Configuración](docs/guide.es.md) · [Criterios editoriales](docs/guide.es.md#criterios-editoriales) · [Perfil y respaldo](docs/guide.es.md#tu-archivo) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md) · [AGPL-3.0](LICENSE)
