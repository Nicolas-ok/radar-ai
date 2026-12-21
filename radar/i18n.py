"""Select the reader's language without changing the process locale or the profile."""

import os
import tomllib
from contextlib import contextmanager
from contextvars import ContextVar

_language = ContextVar("radar_language", default="es")
MONTHS_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEKDAYS_EN = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def detect(override, home):
    preference = override or os.getenv("RADAR_LANG")
    if not preference:
        try:
            with (home / "config.toml").open("rb") as f:
                prefs = tomllib.load(f).get("preferences", {})
            if isinstance(prefs, dict):
                preference = prefs.get("language")
        except FileNotFoundError:
            pass
    if preference in ("es", "en"):
        return preference
    if preference not in ("auto", "", None):
        raise ValueError("language / idioma: auto, es, en")
    locale = next((os.getenv(k) for k in ("LC_ALL", "LC_MESSAGES", "LANG") if os.getenv(k)), "")
    return "es" if locale.lower().replace("-", "_").split(".")[0].split("_")[0] == "es" else "en"


@contextmanager
def using(language):
    token = _language.set(language)
    try:
        yield
    finally:
        _language.reset(token)


def english():
    return _language.get() == "en"


def number(value):
    """Localize a decimal string without rounding the reported precision."""
    return value if english() else value.replace(".", ",")


def tr(es, en):
    return en if english() else es


# Labels are translated at display time. Stored topics and decisions never change.
_LABELS = {
    "Hoy": "Today",
    "Últimos siete días": "Last seven days",
    "Siete días": "Seven days",
    "Guardados": "Saved",
    "Seguir o dejar de seguir desde la lectura": "Follow or unfollow while reading",
    "Elegir otra sugerencia de proyecto": "Choose another project suggestion",
    "Mis proyectos": "My projects",
    "Ver proyectos. + para seguir y − para quitar.": "My projects. + to follow and - to remove.",
    "En seguimiento": "Watching",
    "Mis preferencias": "Preferences",
    "Todas": "All",
    "Sin leer": "Unread",
    "Con afinidad": "Matches",
    "Otros temas": "Other topics",
    "Fuentes": "Sources",
    "Criterio editorial": "Editorial criteria",
    "Índice": "Index",
    "Lectura": "Reading",
    "Evidencia": "Evidence",
    "Ayuda · Atajos": "Help · Shortcuts",
    "Materiales": "Materials",
    "Robótica": "Robotics",
    "Conducción autónoma": "Self-driving cars",
    "Energía eólica": "Wind power",
    "Energía solar": "Solar power",
    "Agentes y automatización": "Agents and automation",
    "Interacción entre agentes": "Agent interaction",
    "Eficiencia de cómputo": "Computing efficiency",
    "Aprendizaje por refuerzo": "Reinforcement learning",
    "Seguridad y control": "Safety and control",
    "Medicina": "Medicine",
    "Biología y química": "Biology and chemistry",
    "Clima": "Climate",
    "Razonamiento": "Reasoning",
    "Matemáticas": "Mathematics",
    "Privacidad": "Privacy",
    "Ciencias de la Tierra": "Earth science",
    "Anuncio del proveedor": "Vendor announcement",
    "Programación": "Programming",
    "Lenguaje y voz": "Language",
    "Visión": "Vision",
    "Geología": "Geology",
    "Cómputo": "Computing",
    "Aprendizaje": "Learning",
    "Agentes": "Agents",
    "Conducción": "Driving",
    "Biociencias": "Life sciences",
    "Lenguaje": "Language",
    "Multitudes": "Crowds",
    "Replicada": "Replicated",
    "Simulación": "Simulation",
    "Campo": "Field",
    "Laboratorio": "Lab",
    "Física": "Physical",
    "En equipos": "On device",
    "Datos": "Data",
    "evaluación propia": "in-house study",
    "artículo": "journal article",
    "cobertura": "report",
    "comunidad": "community",
    "Solo semana": "Weekly only",
    "Apto": "Eligible",
    "Descarte": "Excluded",
    "Retirado": "Withdrawn",
    "Tema sugerido · MiniLM": "Suggested topic · MiniLM",
    "Qué se investigó": "Research question",
    "Qué encontraron": "What changed",
    "Por qué importa": "Why it matters",
    "Para qué podría servir": "Possible use",
    "Qué falta comprobar": "Open questions",
    "Hasta dónde llega la prueba": "Study limits",
    "Cómo leer la cifra": "How to read the number",
    "Extracto original": "Original excerpt",
    "Estado de los canales": "Channel status",
    "Detalle de la consulta": "Request details",
    "Cómo leer la cobertura": "Understanding coverage",
    "Fuente y fecha": "Source and date",
    "Qué detectó RADAR": "What RADAR found",
    "Tus temas": "Your topics",
    "fuente primaria": "primary source",
    "intervención de IA": "AI involvement",
    "cambio medido y referencia": "measured change and baseline",
    "resultado formal con argumento": "formal result with proof",
    "réplica con resultado negativo": "negative replication",
    "primera demostración evaluada": "first demonstration tested",
    "prueba física o ensayo identificado": "physical test or trial",
    "contexto de campo o ensayo": "field or trial setting",
    "condición comparable explícita": "explicit comparison conditions",
    "consumo de recursos medido": "resource use measured",
    "métrica agregada de interpretación limitada": "aggregate metric with limited interpretability",
    "frecuencia con denominador explícito": "rate with explicit denominator",
    "menciona material de evaluación": "evaluation data mentioned",
    "tema prioritario": "priority topic",
    "menciona una evaluación": "evaluation mentioned",
    "Falta una fuente primaria.": "No primary source.",
    "El contenido promueve una venta.": "Promotional content.",
    "Sin vínculo comprobable con IA.": "No clear link to AI.",
    "Contenido insuficiente para contrastar.": "Too little information to check.",
    "No se pudo vincular la tarea con un resultado material respaldado.": "No supported material result could be linked to the task.",
    "Retiro explícito de la fuente.": "Explicitly withdrawn by the source.",
    "Sin fecha verificable de publicación primaria.": "No verifiable original publication date.",
    "Fecha futura.": "Future date.",
    "Publicación original de más de 72 horas.": "Original publication older than 72 hours.",
    "Falta la fecha de la versión inicial.": "Missing original version date.",
    "revisión": "review",
    "redacción": "writing",
    "caché": "cache",
    "fallo": "failed",
    "reservado": "reserved",
    "interrumpido": "interrupted",
    "síntesis": "summary",
    "redaccion": "writing",
    "hibrido": "hybrid",
    "confuso": "unclear",
    "insuficiente": "insufficient",
}


def label(value):
    if not english():
        return value
    if value.startswith("Límite declarado · "):
        return "Reported limit · " + value.partition(" · ")[2]
    return _LABELS.get(value, value)


def source_name(name):
    if not english():
        return name
    prefix, separator, topic = name.partition(" · ")
    return (
        prefix
        + separator
        + {
            "aplicaciones": "applications",
            "eficiencia": "efficiency",
            "robótica": "robotics",
            "IA": "AI",
            "materiales": "materials",
        }.get(topic, topic)
    )


def notice(text):
    """Localize diagnostics already saved by earlier releases."""
    if not english():
        return text
    for original, translation in _NOTICES.items():
        text = text.replace(original, translation)
    return text


_NOTICES = {
    "entradas omitidas por fecha incompatible con el identificador": "entries skipped because date and identifier disagree",
    "sin confirmación": "unconfirmed",
    "revisar identidad": "check identity",
    "coinciden título y DOI": "title and DOI match",
    "Archivo semanal": "Weekly archive",
    "nuevos registros de": "new records from",
    "primeras versiones recientes": "recent first versions",
    "entradas omitidas o duplicadas": "skipped or duplicate entries",
    "registros excluidos o incompletos": "excluded or incomplete records",
    "sin fecha válida": "without a valid date",
    "originales consultados": "originals checked",
    "sin texto suficiente": "insufficient text",
    "Original limitado a 18 000 caracteres": "Original limited to 18,000 characters",
    "Muestra limitada a 100 artículos": "Sample limited to 100 papers",
    "Tiempo agotado": "Timed out",
    "Fallo de red o lectura": "Network or read error",
    "Fallo de verificación TLS": "TLS verification failed",
    "Error de consulta a OpenAlex": "OpenAlex request failed",
    "OpenAlex en pausa por límite de consultas": "OpenAlex paused due to rate limits",
    "revisá tu cuota o OPENALEX_API_KEY": "check your quota or OPENALEX_API_KEY",
    "Falló la sincronización": "Sync failed",
    "XML ilegible": "Unreadable XML",
    "Respuesta demasiado grande": "Response too large",
    "Destino de red no autorizado": "Network destination not allowed",
    "Respuesta bibliográfica vacía": "Empty bibliographic response",
    "No se pudo asignar una identidad única.": "Could not assign a unique ID.",
    "Habilitá alguna fuente en config.toml": "Enable at least one source in config.toml",
    "Revisá las opciones de": "Check settings in",
    "Revisá [preferences] en": "Check [preferences] in",
    "Configuración de Ollama inválida": "Invalid Ollama configuration",
    "Revisá el modo y los presupuestos en": "Check mode and limits in",
    "Revisá lector.json": "Check lector.json",
}
_LABELS.update(
    {
        "La edición actual y una selección de la semana": "Today's edition and highlights from the week",
        "Recorré los hallazgos de los últimos siete días": "Browse findings from the past seven days",
        "Volvé a las noticias que marcaste con g": "Revisit the stories you saved with g",
        "Estudios que todavía necesitan más evidencia": "Studies that still need more evidence",
        "Ajustá la lectura y consultá qué temas favorecen tus votos": "Adjust reading options and see which topics your votes favor",
        "Recorrer": "Navigation",
        "Índice y preferencias": "Index and preferences",
        "Buscar. En Hoy incluye Guardados y lecturas anteriores.": "Search. Today includes saved and previously read stories.",
        "Elegir una noticia o desplazar el texto": "Select a story or scroll",
        "Leer la noticia seleccionada": "Read the selected story",
        "Abrir por número. El 0 abre la décima.": "Open a story by number. Use 0 for the tenth.",
        "Página siguiente o anterior": "Next or previous page",
        "Volver": "Back",
        "Salir": "Quit",
        "Investigar": "Research",
        "Consultar pasajes y fuentes": "Inspect passages and sources",
        "Copiar la nota con contexto y fuente": "Copy the story with context and source",
        "Abrir el original en el navegador": "Open the original in a browser",
        "Ver el criterio editorial": "See why RADAR selected this study",
        "Filtrar por lectura o afinidad": "Filter by reading status or affinity",
        "Ver la cobertura y el estado de los canales": "Check coverage and channel status",
        "Consultar fuentes pendientes": "Refresh pending sources",
        "Personalizar": "Personalize",
        "Guardar o quitar de guardados": "Save or remove a story",
        "Marcar como leída o sin leer": "Mark read or unread",
        "Votar útil o irrelevante": "Vote useful or irrelevant",
        "Deshacer el último guardado o voto": "Undo the last save or vote",
        "En lectura, marcar como poco clara o deshacer": "While reading, mark a story as unclear or undo the mark",
        "1–9 y 0": "1–9 and 0",
    }
)
_LABELS.update(
    {
        "Pronóstico de energía eólica": "Wind power forecasting",
        "Pronósticos meteorológicos": "Weather forecasts",
        "Privacidad de datos clínicos": "Clinical data privacy",
        "Diseño de aceros con IA": "AI-assisted steel design",
        "Diseño de aleaciones con IA": "AI-assisted alloy design",
        "Diseño de materiales con IA": "AI-assisted materials design",
        "Análisis de evidencia geológica": "Geological evidence",
        "Coordinación entre agentes de IA": "AI agent coordination",
        "Agentes de IA para analizar datos": "AI agents for data analysis",
        "Reconocimiento de voz": "Speech recognition",
        "Investigación molecular": "Molecular research",
        "Investigación clínica con IA": "AI in clinical research",
        "Modelos de clima": "Climate models",
        "Análisis de imágenes": "Image analysis",
        "Límites matemáticos de la IA": "Mathematical limits of AI",
        "Razonamiento y planificación": "Reasoning and planning",
        "Agentes de IA": "AI agents",
        "Eficiencia de los modelos": "Model efficiency",
        "Modelos de lenguaje": "Language models",
        "Medición del pulso": "Heart rate monitoring",
        "Reconocimiento de imágenes": "Image recognition",
        "Gestión de servicios en la nube": "Cloud management",
        "Escritura de programas": "Writing software",
        "Corrección de programas": "Fixing software",
        "Traducción automática": "Machine translation",
        "Detección de objetos": "Object detection",
        "Pronóstico del tiempo": "Weather forecasting",
        "Manipulación de objetos con robots": "Robotic manipulation",
        "Preguntas sobre imágenes": "Answering questions about images",
        "Búsqueda de documentos": "Finding documents",
        "Generación de imágenes": "Image generation",
        "Análisis de imágenes médicas": "Medical imaging",
        "Búsqueda de materiales": "Materials discovery",
        "Servicios de IA": "AI services",
        "Videojuegos": "Games",
        "Creación de gráficos": "Graphic design",
        "Análisis de muestras de tejido": "Tissue analysis",
        "Servicios de salud": "Healthcare",
        "Gestión de datos en memoria": "Caching",
        "Análisis de documentos": "Document analysis",
        "Pronósticos": "Forecasting",
        "Respuestas a preguntas": "Question answering",
        "Desarrollo de software": "Software development",
        "Navegación web": "Web browsing",
        "Problemas de matemática": "Math problems",
        "Síntesis de voz": "Speech synthesis",
        "Generación de video": "Video generation",
        "Análisis de datos": "Data analysis",
        "Planificación": "Planning",
        "Cálculos de IA": "AI workloads",
        "llegar al destino": "reach the destination",
        "encontrar lo que se buscaba": "find the target",
        "agarrar el objeto": "pick up the object",
        "ejecutar la tarea": "run the task",
        "completar la tarea": "complete the task",
    }
)
