"""Recover one comparison with one or two explicitly attributed measurements."""

import re
from dataclasses import dataclass

from .english import measurement
from .i18n import label, tr
from .plain import MEASURES, N, notation
from .relations import CAUTION, MORE, NEXT, RESOURCES, SUBJECTS
from .scoped import METRICS, guarded

# Syntax and measure vocabulary are independent. Never attach a bare percentage
# to the nearest metric, or infer a change from the size of a sample.
_RESOURCES = {
    name: key
    for name, key in RESOURCES.items()
    if key
    in {
        "runtime",
        "latency",
        "training time",
        "peak memory",
        "memory",
        "energy consumption",
        "cost",
    }
}
_RESOURCES.update(
    {
        "total runtime": "runtime",
        "total cost": "cost",
        "inference cost": "inference cost",
        "energy consumption": "energy consumption",
        "parameter count": "parameters",
        "active parameters": "active",
        "parameters": "parameters",
        "query encoding time": "encoding",
        "operational carbon emissions": "carbon",
        "per-query latency": "query",
    }
)
_RATES = {
    "accuracy": "accuracy",
    "success rate": "success rate",
    "pass rate": "pass",
}


def alternatives(mapping):
    return "(?P<metric>" + "|".join(map(re.escape, sorted(mapping, key=len, reverse=True))) + ")"


_RESOURCE = alternatives(_RESOURCES)
_RATE = alternatives(_RATES)
_AMOUNT = rf"(?P<bound>up to |over |more than |at least )?(?P<value>{N})"
_PERCENT = _AMOUNT + r"%"
_POINTS = _AMOUNT + r" percentage points?"
_DROP = r"(?:reduc(?:e[sd]?|ing)|cuts?|cutting|lowers?|lowered|lowering)"
_RISE = r"(?:improv(?:e[sd]?|ing)|increas(?:e[sd]?|ing)|rais(?:e[sd]?|ing)|boost(?:ed|s|ing)?)"
_FACTOR = _AMOUNT + r"(?P<factor>×|x)"
_VOLUME = {"throughput": "throughput"}
_SPEED = {"inference": "speed", "inference speed": "speed", "inference speeds": "speed"}
_PATTERNS = [
    (_VOLUME, _FACTOR + r" (?:higher|greater|the) " + alternatives(_VOLUME)),
    (_SPEED, _FACTOR + r" faster " + alternatives(_SPEED)),
    (_RESOURCES, _FACTOR + r" reduction in " + _RESOURCE),
    (_RESOURCES, _DROP + r" (?:the )?" + _RESOURCE + r" by " + _AMOUNT + r"(?P<factor>×|x)"),
    (_RATES, r"(?:average |overall )" + _RATE + r" by " + _POINTS),
    (_RESOURCES, _DROP + r" (?:the )?" + _RESOURCE + r" by " + _PERCENT),
    (_RESOURCES, _PERCENT + r" (?:reduction|decrease|savings?) in " + _RESOURCE),
    (_RESOURCES, r"(?:reduction|decrease) in " + _RESOURCE + r" of " + _PERCENT),
    (_RESOURCES, _PERCENT + r" (?:lower|less|fewer|shorter|reduced) " + _RESOURCE),
    (_RATES, _RISE + r" (?:the )?(?:average |overall )?" + _RATE + r" by " + _POINTS),
    (_RATES, r"(?:gain|increase|improvement) of " + _POINTS + r" in " + _RATE),
    (_RATES, _RATE + r" (?:rose|increased|improved|improves|increases) by " + _POINTS),
]
_PATTERNS = [
    (mapping, re.compile(r"(?<![\w.+–~-])" + p + r"(?=$|[ ,;.])")) for mapping, p in _PATTERNS
]
_UNSAFE = re.compile(
    r"\b(?:expect\w*|predicts?|hope\w*|aim\w*|plans?|previous stud\w*|prior stud\w*|"
    r"drop in accuracy|accuracy drop|loss in accuracy|accuracy fell|performance hit|"
    r"compared (?:with|to) our|(?:baseline|reference) (?:reduc\w*|cut\w*|achiev\w*)|"
    r"instead|projected|hypothetical|predicted|forecast to|targeted|estimated|simulated|"
    r"trade.off|at the expense|loss of|worse|slower|lower accuracy|decline|degrad\w*|"
    r"potentially|on paper|designed to|aiming|adversarial|jailbreak|prior studies|"
    r"reported by|optimistic|theoretical|at most|approximately|about|around|almost|"
    r"between|respectively|ranging|averaged over|in theory|balanced accuracy|"
    r"top[- ]?\d+|error rate|relative accuracy|fewer than)\b"
)
_SMALL_LOSS = re.compile(r"\bwith (?:a )?(?:slight|small|minimal|minor) accuracy loss\b", re.I)
_CAVEAT = re.compile(
    r"\b(?:fail\w*|wors\w*|degrad\w*|disappear\w*|revers\w*|not significant|"
    r"trade.off|did not|at the expense|declin\w*|less accurate)\b",
    re.I,
)
_REFERENCE = re.compile(
    r"\b(?:baseline[s]?|compared (?:with|to)|relative to|versus|against|over (?:the |an? )?[a-z][\w-]*|matches|matched|outperforms?)\b"
)
_SCOPE = re.compile(
    r"\b(?:experiments?|trials?|evaluations?|benchmarks?|datasets?|test(?:s|ed)?|measured)\b"
)


@dataclass(frozen=True)
class Change:
    metric: str
    value: str
    bound: str
    points: bool
    quote: str
    factor: bool = False
    average: bool = False


def extract(quote):
    # Strip only presentation markup. The original stays in the evidence view.
    s = notation(re.sub(r"\\(?:textbf|mathbf|emph|textit)\{([^{}]+)\}", r"\1", quote)).lower()
    s = re.sub(r"(?<=\d)\s*\\times(?!\w)", "×", s)
    if (
        guarded(s)
        or _UNSAFE.search(s)
        or CAUTION.search(s.replace("more than ", "").replace("at least ", ""))
    ):
        return
    if not (_REFERENCE.search(s) or _SCOPE.search(s)):
        return
    if re.search(
        r"\d\s*(?:to |[-–]|or |and )\s*\d|(?<!\w)[<>~≈]|\b(?:instead|except|only|relative gain|less than)\b",
        s,
    ):
        return
    # A second number must have its own unit and measure. Ambiguous lists
    # and one measure with two different comparators require manual review.
    quantities = list(re.finditer(r"\d+(?:\.\d+)?(?:%| percentage points?\b|[×x](?!\w))", s))
    if len(quantities) not in (1, 2):
        return
    changes = []
    last = 0
    for quantity in quantities:
        for mapping, pattern in _PATTERNS:
            m = next((m for m in pattern.finditer(s) if m.start("value") == quantity.start()), None)
            if m:
                group = mapping
                break
        else:
            return
        before = s[: m.start()]
        if re.search(
            r"(?:up to|at least|over|more than|as much as|at most|around|nearly|approximately)\s*(?:an? )?$",
            before,
        ):
            return
        if (
            group is _RATES
            and m[0].startswith(("average ", "overall "))
            and not re.search(_RISE + r" [\w-]* ?$", before)
        ):
            return
        if re.search(r"\b(?:up to|at least|more than)\b", before):
            return
        bound = (m["bound"] or "").strip()
        value = m["value"]
        factor = bool(m.groupdict().get("factor"))
        if factor:
            if not 1 < float(value) or m["metric"] in (
                "parameter count",
                "active parameters",
                "parameters",
            ):
                return
        elif not 0 < float(value) <= 100 or (
            float(value) == 100 and bound in ("over", "more than")
        ):
            return
        if re.match(r"\s*(?:to|or|[-–])\s*\d", s[m.end() :]):
            return
        if len(quantities) == 1 and re.match(r"\s+(?:and|or)\s+", s[m.end() :]):
            return
        metric = group[m["metric"]]
        if changes and (
            factor
            or changes[0].factor
            or group is _RATES
            or changes[0].points
            or metric == changes[0].metric
            or bound
            or changes[0].bound
            or not re.fullmatch(r",? and (?:a |an )?", s[last : m.start()])
        ):
            return
        changes.append(
            Change(
                metric,
                value,
                bound,
                group is _RATES,
                quote,
                factor,
                "on average" in s or "average " in m[0],
            )
        )
        last = m.end()
    if re.search(r"\b(?:accuracy|performance|quality) loss\b", s):
        if len(changes) != 1 or changes[0].metric != "speed" or not _SMALL_LOSS.search(s):
            return
    return changes


def describe(change):
    key = change.metric
    if key in {"parameters", "active"}:
        name = tr(
            "Los parámetros activos" if key == "active" else "Los parámetros del modelo",
            "Active parameters" if key == "active" else "Model parameters",
        )
        return (
            name,
            tr(
                "Los parámetros son valores que el modelo usa para producir una respuesta. Usar menos no garantiza que responda antes.",
                "Parameters are values a model uses to produce an answer. Fewer do not guarantee faster responses.",
            ),
            tr(
                "Puede orientar una comparación de modelos para equipos con recursos limitados.",
                "This could guide comparisons of models for devices with limited resources.",
            ),
        )
    if key == "carbon":
        return (
            tr("Las emisiones de carbono durante el uso", "Carbon emissions during operation"),
            tr(
                "El impacto de usar un sistema se acumula con cada consulta.",
                "The impact of running a system adds up over repeated requests.",
            ),
            tr(
                "Podría orientar dónde procesar las consultas para reducir las emisiones.",
                "This could guide where requests are processed to reduce emissions.",
            ),
        )
    if key == "encoding":
        return (
            tr("El tiempo de preparar la consulta", "Query preparation time"),
            tr(
                "El buscador debe convertir la pregunta a un formato que pueda comparar.",
                "Search must first convert the query to a comparable format.",
            ),
            tr(
                "Podría reducir la espera antes de iniciar la búsqueda.",
                "It could reduce waiting before the search starts.",
            ),
        )
    if key == "query":
        return (
            tr("La espera por consulta", "Wait time per query"),
            tr(
                "Cada consulta puede demorar el siguiente paso.",
                "Each query can delay the next step.",
            ),
            tr(
                "Podría ayudar a elegir un buscador para consultas en vivo.",
                "This could help select a search system for live queries.",
            ),
        )
    if key == "speed":
        key = "latency"
    m = measurement(key, MORE.get(key) or METRICS.get(key) or MEASURES[key])
    return m.name, m.meaning, m.use


def render(c, title):
    name, context, use = describe(c)
    bound = {
        "": "",
        "over": tr("más de ", "more than "),
        "more than": tr("más de ", "more than "),
        "up to": tr("hasta ", "up to "),
        "at least": tr("al menos ", "at least "),
    }[c.bound]
    value = c.value.replace(".", tr(",", "."))
    if c.metric == "throughput":
        result = tr(
            f"En el mismo tiempo, el sistema procesó {bound}{value} veces el volumen de trabajo de la referencia.",
            f"In the same time, the system processed {bound}{value} times the reference workload.",
        )
        limit = tr(
            "Procesar más solicitudes a la vez no implica que cada respuesta llegue antes.",
            "Handling more requests in parallel does not guarantee a faster individual reply.",
        )
    elif c.metric == "speed":
        result = tr(
            f"La velocidad de procesamiento alcanzó {bound}{value} veces la de referencia.",
            f"The model processed data at {bound}{value} times the reference speed.",
        )
        limit = tr(
            "Se midió la velocidad al usar el modelo, no el tiempo de entrenamiento.",
            "The test measured processing speed, not training time.",
        )
    elif c.factor:
        result = tr(
            f"{name} {'se redujeron' if c.metric == 'carbon' else 'se redujo'} por un factor de {bound}{value}.",
            f"{name} fell by a factor of {bound}{value}.",
        )
        limit = tr(
            "El factor indica por cuánto se dividió el valor inicial. No es un porcentaje.",
            "The factor divides the initial value. It is not a percentage.",
        )
    elif c.points:
        result = tr(
            f"{name} subió {bound}{value} puntos porcentuales.",
            f"{name} rose by {bound}{value} percentage points.",
        )
        limit = tr(
            "El cambio se mide en puntos porcentuales. No indica el porcentaje final de aciertos.",
            "This is a change in percentage points, not the final score.",
        )
    elif c.metric in ("parameters", "active"):
        noun = (
            tr("parámetros activos", "active parameters")
            if c.metric == "active"
            else tr("parámetros", "parameters")
        )
        result = tr(
            f"El modelo usó {bound}un {value}% menos de {noun}.",
            f"The model used {bound}{value}% fewer {noun}.",
        )
        limit = tr(
            "El recuento no mide el consumo de energía ni la calidad de las respuestas.",
            "The count measures neither energy use nor answer quality.",
        )
    else:
        verb = "bajaron" if c.metric == "carbon" else "bajó"
        result = tr(f"{name} {verb} {bound}un {value}%.", f"{name} fell by {bound}{value}%.")
        limit = tr(
            "La reducción corresponde a esta prueba. El ahorro puede variar al cambiar de equipo o de tarea.",
            "The reduction applies to this test. Savings may differ on other hardware or tasks.",
        )
    if re.search(
        r"\b(?:maintains?|maintaining|preserving|preserves?) (?:the |its )?(?:same |original )?accuracy(?: levels)?\b",
        c.quote,
        re.I,
    ):
        result += tr(
            " El equipo informó que mantuvo la proporción de aciertos.",
            " The team reported that accuracy held steady.",
        )
    if c.average:
        result = tr("En promedio, ", "On average, ") + result[0].lower() + result[1:]
    if c.bound == "up to":
        limit = tr(
            "Es el máximo informado. La mejora habitual puede ser menor.",
            "This is the reported maximum. Typical gains may be smaller.",
        )
    return dict(
        title=result.rstrip("."),
        short=result.rstrip("."),
        summary=result,
        context=context,
        use=use,
        limit=limit,
        fact=value + ("×" if c.factor else tr(" puntos", " points") if c.points else "%"),
        family=c.metric + "/change",
        evidence=[title, c.quote],
        extractive=True,
    )


def recover(d):
    lines = re.split(r"(?<=[.!?])\s+", d.primary.text)
    hits = []
    for i, line in enumerate(lines):
        if not line or line not in d.passage:
            continue
        change = extract(line)
        if change and not any(NEXT.search(t) or _CAVEAT.search(t) for t in lines[i + 1 : i + 3]):
            hits.append(change)
    if len(hits) == 1:
        first, *rest = hits[0]
        story = render(first, d.primary.title)
        if rest:
            secondary = render(rest[0], d.primary.title)
            story["summary"] += " " + secondary["summary"]
            story["limit"] = tr(
                "Son dos medidas distintas. Sus porcentajes no se suman.",
                "These are separate measures. Their percentages cannot be added.",
            )
        subject = topic(d.primary.title, first.quote)
        heading = headline(first, subject)
        if _SMALL_LOSS.search(first.quote):
            heading = tr(
                "La IA procesó los datos más rápido, pero perdió precisión",
                "The model processed data faster but lost accuracy",
            )
            story["summary"] += tr(
                " Según los autores, el modelo perdió algo de precisión.",
                " The authors report that the model lost a little accuracy.",
            )
            story["use"] = tr(
                "Conviene medir cuántos errores adicionales se aceptarían a cambio de una respuesta más rápida.",
                "Check how many extra mistakes would be acceptable in exchange for faster responses.",
            )
        if (
            heading
            and len(heading) <= 74
            and (first.bound != "up to" or _SMALL_LOSS.search(first.quote))
        ):
            story.update(title=heading, short=heading, headline=heading)
        return story


def topic(title, quote):
    """Only use topics visible in the cited text. Prefer a specific task over a field."""
    for fragment in (title, quote):
        for pattern, es, en in (
            (
                r"spoken dialogue|speech dialogue|voice assistants?",
                "Asistentes de voz",
                "Voice assistants",
            ),
            (
                r"time[- ]series question answering",
                "Preguntas sobre series de datos",
                "Questions about time series",
            ),
            (r"retrievers?|document retrieval", "Búsqueda de información", "Information retrieval"),
            (r"function[- ]calling|tool use", "Uso de herramientas", "Tool use"),
            (
                r"public charging|electric vehicles?[- ]charging",
                "Carga de vehículos eléctricos",
                "EV charging",
            ),
            (
                r"transformer architectures?|neural architectures?",
                "Diseño de modelos",
                "Model design",
            ),
            (
                r"text summarization|document summarization",
                "Resumen de textos",
                "Text summarization",
            ),
            (r"text classification", "Clasificación de textos", "Text classification"),
        ):
            if re.search(r"\b(?:" + pattern + r")\b", fragment, re.I):
                return tr(es, en)
        for pattern, name in SUBJECTS.items():
            if re.search(r"\b(?:" + pattern + r")\b", fragment, re.I):
                return label(name)
    return ""


def headline(change, subject):
    if not subject or change.metric in ("speed", "throughput"):
        return ""
    if change.points:
        body = (
            tr("subió la proporción de aciertos", "accuracy improved")
            if change.metric == "accuracy"
            else tr("se superó una mayor proporción de pruebas", "a larger share of tests passed")
        )
    elif change.metric == "carbon":
        body = tr("bajaron las emisiones durante el uso", "emissions fell during use")
    elif change.metric in ("active", "parameters"):
        body = (
            tr("se usaron menos parámetros activos", "fewer active parameters were used")
            if change.metric == "active"
            else tr("se usaron menos parámetros", "fewer parameters were used")
        )
    else:
        name = describe(change)[0].lower()
        body = tr("bajó " + name, name + " fell")
    return f"{subject} · {body}"
