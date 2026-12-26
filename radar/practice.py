"""Identify practical tasks for ranking and diversity."""

import re

from .core import fold

_AI = re.compile(
    r"\b(?:ai|ia|llms?|agents?|agentes?|agentic|chatbots?|prompts?|prompting|"
    r"language models?|modelos de lenguaje|inteligencia artificial|coding assistants?)\b"
)
_METHOD = re.compile(
    r"\b(?:how (?:i|we|to)|i (?:use|built|asked|gave|spent|tested|tried)|we (?:use|started)|"
    r"before you ask|the most effective|i.ve found|i.ve built|i made|i find that|how .{1,35} (?:uses?|built|replaced)|"
    r"what i learned|experiments? (?:we|they)|screenshares?|construi|desarrolle|he creado|aprendi|"
    r"my workflow|tips|use cases?|live demo|step.by.step|learn how|check its own work|"
    r"what you.ll learn|tutorial|como (?:usar|uso|utilizo|automatizar)|paso a paso|consejos|casos de uso)\b"
)
# Match the task in the source, not the publisher or product.
_TASKS = (
    (r"customer interviews?|entrevistas?|customer feedback|user research", "interviews"),
    (r"frameworks?|methodologies|methods|metodologias?|metodos?", "methods"),
    (
        r"word count|\d+ (?:words|palabras)|summariz(?:e|ing) (?:a|the|this|my)|resumir|resumen",
        "summary",
    ),
    (r"animations?|animated|animacion|animado", "animation"),
    (
        r"project.scoped skills|agent skills|across.{1,20}skills|reusable instructions|instrucciones reutilizables",
        "skills",
    ),
    (r"notifications?|inbox|notificaciones|bandeja de entrada", "inbox"),
    (r"meeting notes|meeting transcripts?|standups?|reunion(?:es)?|minutas?", "meetings"),
    (r"roadmaps?|hojas de ruta|planning|planificacion", "planning"),
    (
        r"automated validation|verification loops?|automatic checks?|validacion automatica",
        "validation",
    ),
    (r"(?<!in.the.)loops?|autonomous|autonomos?", "loops"),
    (r"small.{0,30}features|early feedback|feedback early|prototyping", "prototype"),
    (r"check its own work|end.to.end|testing|debugging|tests?|pruebas", "testing"),
    (r"shared workspace|handoffs?|espacio compartido", "workspace"),
    (r"memory|context|memoria|contexto|instructions|instrucciones", "memory"),
    (r"video|images?|imagenes", "media"),
    (r"agents?|agentes?|automation|automatizacion|coding|programacion", "automation"),
)


def _body(item):
    text = fold(item.text[:2400])
    # A generated illustration or a sponsor is not evidence about the article.
    text = re.sub(r"imagen generada con ia|ai.generated image", "", text)
    return re.sub(r"brought to you by.{0,1200}?today.s (?:episode|post)", "", text)


def ai_related(item):
    return bool(_AI.search(fold(item.title) + " " + _body(item)))


def task(item):
    if item.kind != "news":
        return ""
    text = fold(item.title) + " " + _body(item)
    method = _METHOD.search(text)
    if not method:
        return ""
    # Read around the method, not the entire newsletter and its unrelated links.
    text = text[max(0, method.start() - 350) : method.end() + 600]
    if not _AI.search(text):
        return ""
    for pattern, name in _TASKS:
        if re.search(r"\b(?:" + pattern + r")\b", text):
            return name
    return ""


def chapters(text):
    """Only complete source spans, bounded by the next timestamp."""
    return re.findall(
        r"\((?:\d{1,2}:)?\d{1,2}:[0-5]\d\) [^()]{3,120}?(?= \((?:\d{1,2}:)?\d{1,2}:[0-5]\d\))",
        text,
    )[:8]
