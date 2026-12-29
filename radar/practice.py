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
    r"what you.ll learn|tutorial|uso (?:la )?ia|como (?:usar|uso|utilizo|automatizar)|paso a paso|consejos|casos de uso)\b"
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
    (
        r"small.{0,30}features|early feedback|feedback early|prototyping|prototipado|retroalimentacion temprana",
        "prototype",
    ),
    (
        r"check its own work|end.to.end|testing|debugging|tests?|pruebas|depuracion|probar codigo",
        "testing",
    ),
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
    # A credit for building the product with AI says little about using it.
    body = re.sub(
        r"\b(?:built|made|created|construi|cree)\b[^.!?]{0,55}\b(?:with ai|con ia)\b",
        "",
        _body(item),
    )
    return bool(_AI.search(fold(item.title) + " " + body))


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


_PROMO = re.compile(
    r"\b(?:watch my|watch the|masterclass|subscribe|sign up|enroll|buy now|use code|"
    r"upgrade to paid|sponsored|partner with|suscribite|inscribete|mira mi|compra ahora|"
    r"^try |live demo|demo en vivo|in this issue|in this episode|what you.ll learn|you.ll learn|aprenderas|en este curso)\b"
)


def promotional(text):
    return bool(_PROMO.search(fold(text)))


def procedure(text):
    """Require an operation and its output or check in the excerpt itself."""
    s = fold(text)
    if promotional(text):
        return False
    return bool(
        re.search(
            r"\b(?:turn(?:s|ed|ing)? .{2,75} into|convert\w* .{2,75} (?:into|en)|"
            r"(?:sort|group)\w* .{2,70} by (?:priority|deadline|urgency|project)|"
            r"(?:agrup|clasific)\w* .{2,70} por (?:prioridad|fecha|urgencia|proyecto)|"
            r"(?:run|execute|ejecut\w*) .{2,220}(?:pass or fail|failed|fall\w*|verific\w*)|"
            r"(?:recorded|grabe|asked|pedi) .{2,240}(?:then|luego|despues)|"
            r"(?:build\w*|constru\w*) .{2,110}(?:feedback early|early feedback|retroalimentacion temprana)|"
            r"(?:compare|compar\w*) .{2,100}(?:flag|marca|identifica)\w*)\b",
            s,
        )
    )


def _example_group(d):
    name = task(d.primary)
    if not name or d.status == "withdrawn":
        return ""
    # A short introduction can precede a walkthrough, feature list or comparison.
    body = _body(d.primary)
    if re.search(
        r"\b1[.)] (?:[\w-]+ ){0,15}(?:run|test|verify|check|ejecutar|probar|verificar)\b", body
    ):
        return "walkthrough"
    if body.count(" - ") >= 3 and re.search(r"\b(?:you can|podes|puedes)\b", body):
        return "capabilities"
    if re.search(r"\b(?:types|kinds|tipos|formas) (?:of|de) [^:]{3,60}: .{40,}", body):
        return "comparison"
    if procedure(d.passage):
        return "coding" if name in {"testing", "validation", "loops", "prototype"} else name
    return ""


def essentials(cards):
    chosen, groups = set(), set()
    for card in cards:
        group = _example_group(card.decision)
        if group and group not in groups:
            groups.add(group)
            chosen.add(card.key)
            if len(chosen) == 3:
                break
    return chosen
