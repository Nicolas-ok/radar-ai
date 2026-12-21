"""Source-bound observations. Never combine values across tests or publications."""

import re
from dataclasses import dataclass
from decimal import Decimal

from .core import Item
from .i18n import english, number, tr

_METRICS = {
    "success rate": "La tasa de éxito",
    "accuracy": "La exactitud",
    "precision": "La precisión",
    "recall": "La sensibilidad",
    "error rate": "La tasa de error",
    "latency": "La latencia",
    "runtime": "El tiempo de ejecución",
    "cost": "El costo",
    "training time": "El tiempo de entrenamiento",
    "memory usage": "El uso de memoria",
    "throughput": "El rendimiento",
}
_METRIC = r"\b(" + "|".join(_METRICS) + r")s?\b"
_VALUE = r"(\d+(?:\.\d+)?)\s*(%|ms|seconds?|minutes?|hours?|gb|mb|watts?|joules?)?"
_INTERVAL = r"rang(?:ed|es?|ing)|var(?:ied|ies|ying)|spanned|spanning"
_BOUNDS = re.compile(rf"\b(?:{_INTERVAL})\b[^.;:0-9]{{0,25}}\b(?:from|between)\s+\d", re.I)
_PAIR = re.compile(
    _METRIC
    + r"([^.;:0-9]{0,38}?)\b(from|between)\s+"
    + _VALUE
    + r"\s*(to|and)\s+"
    + _VALUE
    + r"(?![\w%])",
    re.I,
)
_POS = re.compile(r"\b(?:rose|grew|increas(?:es?|ed)|improv(?:es?|ed)|rais(?:es?|ed))\b", re.I)
_NEG = re.compile(r"\b(?:fell|dropped|decreas(?:es?|ed)|reduc(?:es?|ed)|lower(?:s|ed)|cut)\b", re.I)
_RISK = re.compile(
    r"\b(?:not|never|no|might|may|could|would|will|should|if|expected|projected|"
    r"aims?|plans?|targeted|predicted|hypothetical|failed to|prior work|previous work)\b|n't|\?",
    re.I,
)
_SCOPE = re.compile(r"\b(?:on|in|across|under|during) [^,;.]{1,90}", re.I)
_REFERENCE = re.compile(r"\b(?:compared (?:with|to)|versus|against|relative to) [^,;.]{1,90}", re.I)
_BOUNDARY = re.compile(r"(?<!\bvs\.)(?<=[.!?])\s+", re.I)
_UNIT_ES = {
    "seconds": "segundos",
    "minutes": "minutos",
    "hours": "horas",
    "watts": "vatios",
    "joules": "julios",
}


@dataclass(frozen=True)
class Claim:
    source: str
    version: str
    start: int
    end: int
    quote: str
    metric: str
    relation: str
    values: tuple[str, ...]
    unit: str
    scope: str
    reference: str
    qualifier: str = ""


def interval(text):
    return bool(
        _BOUNDS.search(text)
        or (
            "between" in text.lower()
            and any(m[3].lower() == "between" for m in _PAIR.finditer(text))
        )
    )


def _part(pattern, text):
    match = pattern.search(text)
    return match[0] if match else ""


_SINGLE = re.compile(
    _METRIC + r"\s+(?:(increas(?:ed|es)|improv(?:ed|es)|decreas(?:ed|es)|fell|rose|dropped) )?"
    r"(by|of) (up to |on average |over )?(\d+(?:\.\d+)?)\s*(%|percentage points?|pp)(?![\w%])",
    re.I,
)


def _single(item, start, end, quote):
    for m in _SINGLE.finditer(quote):
        metric, verb, mode, bound, value, unit = m.groups()
        prefix = quote[: m.start()].rsplit(",", 1)[-1].split()[-2:]
        if mode.lower() == "of":
            relation = "level"
            if verb or unit != "%":
                continue
        else:
            action = verb or " ".join(prefix)
            up, down = bool(_POS.search(action)), bool(_NEG.search(action))
            if up == down:
                continue
            relation = "increase" if up else "decrease"
        unit = "%" if unit == "%" else "pp"
        if (relation != "increase" or unit == "pp") and Decimal(value) > 100:
            continue
        qualifier = {"up to ": "maximum", "on average ": "mean", "over ": "lower_bound"}.get(
            (bound or "").lower(), ""
        )
        yield Claim(
            item.id,
            item.version,
            start,
            end,
            quote,
            metric.lower(),
            relation,
            (value,),
            unit,
            _part(_SCOPE, quote),
            _part(_REFERENCE, quote),
            qualifier,
        )


def _parse(item, start, end):
    quote = item.text[start:end]
    if _RISK.search(quote):
        return
    yield from _single(item, start, end, quote)
    for match in _PAIR.finditer(quote):
        metric, link, prep, a, u, join, b, v = match.groups()
        metric = metric.lower()
        unit = (v or "").lower()
        if (
            not unit
            or (u and u.lower() != unit)
            or (prep.lower(), join.lower()) not in {("from", "to"), ("between", "and")}
        ):
            continue
        x, y = Decimal(a), Decimal(b)
        if unit == "%" and max(x, y) > 100:
            continue
        if prep.lower() == "between" or interval(match[0]):
            relation = "range"
            if x > y:
                continue
        else:
            prefix = quote[: match.start()].rsplit(",", 1)[-1].split()[-2:]
            direction = " ".join([*prefix, link])
            up, down = _POS.search(direction), _NEG.search(direction)
            if (
                (up and x >= y)
                or (down and x <= y)
                or not (up or down or re.search(r"\bwent\b", link, re.I))
            ):
                continue
            relation = "change"
        yield Claim(
            item.id,
            item.version,
            start,
            end,
            quote,
            metric,
            relation,
            (a, b),
            unit,
            _part(_SCOPE, quote),
            _part(_REFERENCE, quote),
        )


def passages(d):
    """Yield complete source sentences. Old decisions use only their recorded excerpt."""
    text = d.primary.text
    windows = getattr(d, "windows", ())
    anchors = {
        (w.start, w.end)
        for w in windows
        if 0 <= w.context_start <= w.start < w.end <= w.context_end <= len(text)
    }
    start = 0
    for split in _BOUNDARY.finditer(text):
        if (start, split.start()) in anchors or text[start : split.start()] in d.passage:
            yield start, split.start()
        start = split.end()
    if start < len(text) and ((start, len(text)) in anchors or text[start:] in d.passage):
        yield start, len(text)


def claims(d):
    if d.status == "withdrawn":
        return ()
    return tuple(f for start, end in passages(d) for f in _parse(d.primary, start, end))


def supported(fact: Claim, item: Item):
    """Recheck the source, sentence boundaries, relation, quantities and qualifiers."""
    if not (0 <= fact.start < fact.end <= len(item.text)):
        return False
    if fact.start and not re.search(r"[.!?]\s+$", item.text[: fact.start]):
        return False
    if fact.end < len(item.text) and not _BOUNDARY.match(item.text, fact.end):
        return False
    return fact in _parse(item, fact.start, fact.end)


def research_card(d, quotes, title, summary, context, use, limit):
    """Keep exact figures and scope across the headline, reader and exports."""
    return dict(
        title=title,
        headline=title,
        summary=summary,
        reading=summary,
        keep_scope=True,
        context=context,
        use=use,
        limit=limit,
        evidence=[d.primary.title, *quotes],
    )


def range_text(metric, a, b, unit):
    def show(value):
        name = unit if english() else _UNIT_ES.get(unit, unit)
        return number(value) + ("" if unit == "%" else " ") + name

    return tr(
        f"{_METRICS[metric]} estuvo entre {show(a)} y {show(b)}.",
        f"{metric.capitalize()} ranged from {show(a)} to {show(b)}.",
    )


def range_story(d):
    if not interval(d.passage):
        return None
    for f in claims(d):
        if f.relation != "range" or f.quote not in d.passage or not supported(f, d.primary):
            continue
        summary = range_text(f.metric, *f.values, f.unit)
        # Keep the price of the result visible when more time was required.
        extra = re.search(
            r"\brequiring (?:only )?(\d+(?:\.\d+)?)[ ~]*(?:s|seconds) more (?:average [\w -]+time|per task)\.",
            f.quote,
            re.I,
        )
        if extra:
            value = extra[1]
            average = "average" in extra[0].lower()
            summary += tr(
                f" Requirió {value.replace('.', ',')} segundos más "
                + ("en promedio." if average else "por tarea."),
                f" It required {value} more seconds " + ("on average." if average else "per task."),
            )
        elif re.search(r"\b(?:while|but|however|cost|trade-off|despite|although)\b", f.quote, re.I):
            break
        return dict(
            title=d.primary.title,
            summary=summary,
            reading=summary,
            keep_scope=True,
            evidence=[d.primary.title, f.quote],
            extractive=True,
            limit=tr(
                "Los extremos describen un intervalo. No indican una evolución.",
                "These bounds describe a range, not a change over time.",
            ),
        )
    return abstain(d)


def abstain(d):
    return dict(
        title=d.primary.title,
        uncertain=True,
        summary=tr(
            "No se pudo confirmar la relación entre las cifras. Consultá el original.",
            "The relationship between the figures is uncertain. Check the source.",
        ),
        evidence=[d.primary.title],
    )


# Units are compared without translating or rounding the source numbers.
_UNITS = {
    "%": "%",
    "percentage points": "pp",
    "puntos porcentuales": "pp",
    "pp": "pp",
    "seconds": "s",
    "second": "s",
    "s": "s",
    "segundos": "s",
    "segundo": "s",
    "ms": "ms",
    "milliseconds": "ms",
    "milisegundos": "ms",
    "minutes": "min",
    "minutos": "min",
    "hours": "h",
    "horas": "h",
    "watts": "w",
    "vatios": "w",
    "joules": "j",
    "julios": "j",
    "gb": "gb",
    "mb": "mb",
    "kwh": "kwh",
}
_AMOUNT = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(" + "|".join(_UNITS) + r")(?![a-z])", re.I)
_MOVE = re.compile(
    r"\b(?:pas[oó]|pasaron|subió|bajó|aumentó|cayó|went|rose|fell|increased|decreased|dropped)\b|→",
    re.I,
)


def _amounts(text):
    text = text.replace(r"\%", "%").replace("~", " ")
    text = re.sub(
        r"(?<![\w.,])(\d+(?:[.,]\d+)?) and (\d+(?:[.,]\d+)?) (percentage points|pp)\b",
        r"\1 \3 and \2 \3",
        text,
        flags=re.I,
    )
    text = re.sub(
        r"(?<![\w.,])(\d+(?:[.,]\d+)?)(?: to | a |--|–|-)(\d+(?:[.,]\d+)?)\s*("
        + "|".join(_UNITS)
        + r")(?![a-z])",
        r"\1 \3 to \2 \3",
        text,
        flags=re.I,
    )
    return [(Decimal(m[1].replace(",", ".")), _UNITS[m[2].lower()]) for m in _AMOUNT.finditer(text)]


def grounded(d, story):
    """Require cited measurements for each sentence, including secondary claims."""
    quotes = [
        q for q in story.get("evidence", ()) if q and q != d.primary.title and q in d.primary.text
    ]
    support = [(line, _amounts(line)) for q in quotes for line in _BOUNDARY.split(q)]
    for field in ("title", "headline", "summary", "reading", "context", "use", "limit", "simple"):
        text = story.get(field)
        if not text or text == d.primary.title:
            continue
        for sentence in _BOUNDARY.split(text):
            needed = _amounts(sentence)
            if not needed or sentence in quotes:
                continue
            move = _MOVE.search(sentence) and len(needed) > 1
            for quote, values in support:
                if (move and interval(quote)) or not _compatible(sentence, quote, needed):
                    continue
                if (
                    field == "reading"
                    and len(needed) == 1
                    and re.search(r"\b(?:about|cerca de un) ", sentence)
                ):
                    values = values + [(round(float(n)), u) for n, u in values if u == "%"]
                if not all(value in values for value in needed):
                    continue
                if (
                    move
                    and needed[0] != needed[1]
                    and values.index(needed[0]) > values.index(needed[1])
                    and not re.search(
                        r"%[,]? (?:compared with|versus) [0-9.]+% (?:for|with) ", quote, re.I
                    )
                ):
                    continue
                break
            else:
                return False
    return True


_MEAN = re.compile(r"\b(?:average|mean|promedio|en media)\b", re.I)
_PEAK = re.compile(r"\b(?:up to|at most|hasta|como máximo)\b", re.I)
_MOTION = re.compile(
    r"\b(?:increased|rose|raised|subió|aumentó|decreased|dropped|fell|bajó|cayó)\b", re.I
)


def _compatible(sentence, quote, needed):
    """Reject contradictory relations, even when all numbers occur in a citation."""
    if _MEAN.search(sentence) and _PEAK.search(quote) and not _MEAN.search(quote):
        return False
    if _PEAK.search(sentence) and _MEAN.search(quote) and not _PEAK.search(quote):
        return False
    if len(needed) != 2 or needed[0][1] != needed[1][1]:
        return True
    source_metrics = {m[1].lower() for m in re.finditer(_METRIC, quote, re.I)}
    named = {m[1].lower() for m in re.finditer(_METRIC, sentence, re.I)}
    if source_metrics and named and named.isdisjoint(source_metrics):
        return False
    if re.search(r"\b(?:from|de|del) \d+[.,]?\d*%? (?:to|a|al) \d", sentence, re.I):
        movement = _MOTION.search(sentence)
        if movement:
            rising = movement[0].lower() in {"rose", "increased", "raised", "subió", "aumentó"}
            if rising != (needed[0][0] < needed[1][0]):
                return False
    return True


@dataclass(frozen=True)
class Observation:
    source: str
    version: str
    start: int
    end: int
    quote: str
    context: str
    measurements: tuple[tuple[str, str], ...]
    claims: tuple[Claim, ...]


def observations(d):
    """Keep literal measurements even if the grammatical relation is unresolved."""
    if d.status == "withdrawn":
        return ()
    item = d.primary
    text = item.text
    anchors = {(w.start, w.end): w for w in getattr(d, "windows", ())}
    results = []
    for start, end in passages(d):
        window = anchors.get((start, end))
        if not window or not 0 <= window.context_start <= start < end <= window.context_end <= len(
            text
        ):
            continue
        quote = text[start:end]
        facts = tuple(_parse(item, start, end))
        results.append(
            Observation(
                item.id,
                item.version,
                start,
                end,
                quote,
                text[window.context_start : window.context_end],
                tuple((str(value), unit) for value, unit in _amounts(quote)),
                facts,
            )
        )
    return tuple(results)


def include_findings(d, story):
    """Expose additional verified passages without turning them into separate cards."""
    if not story or d.status not in {"eligible", "weekly"} or not getattr(d, "windows", ()):
        return story
    evidence = list(story.get("evidence") or ())
    if not evidence or evidence[0] != d.primary.title:
        return story
    for result in observations(d):
        quote = result.quote
        if quote and not any(quote in cited for cited in evidence[1:]):
            evidence.append(quote)
    return dict(story, evidence=list(dict.fromkeys(evidence)))
