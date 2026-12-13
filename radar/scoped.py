"""Bind a resource reduction to its own experiment and comparator before writing prose."""

import re
from dataclasses import dataclass

from .meaning import contextualize
from .plain import MEASURES, UNSURE, Measure, notation

TOKENS = Measure(
    "La cantidad de fragmentos de texto por consulta",
    "¿Cuánto texto procesó el sistema por consulta?",
    "El sistema divide el texto en fragmentos que pueden ser más cortos que una palabra.",
    "Podría ayudar a estimar el consumo de un servicio que cobra por fragmento procesado.",
)
METRICS = {
    "cost": MEASURES["cost"],
    "latency": MEASURES["latency"],
    "peak gpu memory": Measure(
        "El pico de memoria de la tarjeta gráfica",
        MEASURES["peak memory"].question,
        MEASURES["peak memory"].meaning,
        MEASURES["peak memory"].use,
    ),
    "per-query token usage": TOKENS,
    "inference cost": Measure(
        "El costo de usar el modelo",
        "¿Cuánto costó usar el modelo?",
        MEASURES["cost"].meaning,
        MEASURES["cost"].use,
    ),
    "total cost": MEASURES["cost"],
    "peak memory": MEASURES["peak memory"],
    "peak memory consumption": MEASURES["peak memory"],
    "memory usage": MEASURES["memory"],
    "inference latency": MEASURES["latency"],
    "energy consumption": MEASURES["energy consumption"],
    "training time": MEASURES["training time"],
    "execution time": MEASURES["runtime"],
}
ACTION = re.compile(
    r"\b(?:reduces|reduced|reducing|cuts|cutting|lowers|lowered|lowering) (?:the )?"
    r"(?P<metric>" + "|".join(METRICS) + r")s? by ",
    re.I,
)
AMOUNT = re.compile(r"(up to |more than |approximately |on average )?(\d{1,3}(?:\.\d+)?)%", re.I)
REFERENCE = re.compile(
    r" (?:compared (?:with|to)|relative to|against|versus|over) ([^%;,]{1,85})", re.I
)
QUALIFIERS = {
    "up to ": "hasta un ",
    "more than ": "más de un ",
    "approximately ": "alrededor de un ",
    "on average ": "en promedio un ",
    "": "un ",
}


@dataclass(frozen=True)
class Reduction:
    metric: str
    value: str
    qualifier: str
    scope: str | None
    reference: str | None
    quote: str


def guarded(line):
    return UNSURE.search(line) or re.search(
        r"\b(?:prior work|previous work|previous studies|failed to|aims?|would|might|"
        r"predicted|proposed target|plans? to|expected to|instead of|rather than|"
        r"attack|adversarial|hypothetical|simulations?|baseline alone)\b",
        line,
        re.I,
    )


def extract(quote):
    line = notation(quote).rstrip(".")
    if guarded(line) or re.search(
        r"\b(?:theory|theoretical|predicts?|aim|expects?|up to approximately|simulated|"
        r"simulation|neglecting|assuming|but|however|although|target|potentially|suggests?)\b",
        line,
        re.I,
    ):
        return
    line = re.sub(r", and (?:the|these) (?:gains|savings|benefits) [a-z -]+$", "", line, flags=re.I)
    clauses = line.split("; ")
    if len(clauses) > 2 or line.count("%") > 2:
        return
    rows = []
    for clause in clauses:
        action = ACTION.search(clause)
        if not action or "%" in clause[: action.start()]:
            return
        metric = action["metric"].lower()
        scope = re.search(r"\bon ([^,;]{1,65}),", clause[: action.start()], re.I)
        prefix = re.match(r"(?:compared (?:with|to)|relative to|against) ([^,;]+),", clause, re.I)
        tail = clause[action.end() :]
        for part in re.split(r" and (?=(?:up to )?\d)", tail):
            amount = AMOUNT.match(part)
            if not amount or not 0 < float(amount[2]) <= 100:
                return
            ref = REFERENCE.fullmatch(part[amount.end() :])
            if not ref and (part[amount.end() :] or not (scope or prefix)):
                return
            if ref and prefix:
                return
            if amount[1] and amount[1].lower() == "more than " and float(amount[2]) == 100:
                return
            ref = ref or prefix
            if ref and re.search(r"\b(?:and|or|to|from|increased|decreased)\b", ref[1], re.I):
                return
            rows.append(
                Reduction(
                    metric,
                    amount[2],
                    (amount[1] or "").lower(),
                    scope[1] if scope else None,
                    ref[1] if ref else None,
                    quote,
                )
            )
    if len(rows) == 2:
        a, b = rows
        if a.metric != b.metric:
            return
        if len(clauses) == 2:
            if not a.scope or not b.scope or a.scope.casefold() == b.scope.casefold():
                return
        elif not a.reference or not b.reference or a.reference.casefold() == b.reference.casefold():
            return
    return rows or None


@dataclass(frozen=True)
class Attempt:
    before: str
    after: str
    quote: str


def first_attempt(quote):
    line = notation(quote)
    if guarded(line) or line.count("%") != 2:
        return
    match = re.search(
        r"\b(?:raises?|raised|improves?|improved|increases?|increased|boosts?) "
        r"(?:the )?pass@1(?: score)? from (\d+(?:\.\d+)?)% to (\d+(?:\.\d+)?)%[.]?$",
        line,
        re.I,
    )
    if match and 0 <= float(match[1]) < float(match[2]) <= 100:
        return Attempt(match[1], match[2], quote)


SCOPES = {
    "training": "entrenamiento",
    "test": "prueba",
    "validation": "validación",
    "development": "desarrollo",
    "math": "matemáticas",
    "non-math": "otras materias",
    "english": "inglés",
    "spanish": "español",
}
LOWER = re.compile(
    r"(?:achieves?|achieved|reports?|shows?|has|delivers?) (around |approximately )?"
    r"(\d+(?:\.\d+)?)% lower (latency|inference latency|execution time|training time) and "
    r"(\d+(?:\.\d+)?)% lower (peak (?:gpu )?memory|memory usage|energy consumption)( on average)?$",
    re.I,
)
ORDERED = re.compile(
    r"(?:reduces|reduced|cuts|lowers) (cost|total cost|inference cost|latency|memory usage) by "
    r"(\d+(?:\.\d+)?)% and (\d+(?:\.\d+)?)% on (?:the )?([a-z-]+) and ([a-z-]+) "
    r"(?:datasets|sets|tasks),? respectively$",
    re.I,
)


def paired(quote):
    line = notation(quote).rstrip(".")
    prefix = re.match(r"(?:compared (?:with|to)|relative to) ([^,;]+), ", line, re.I)
    if not prefix or guarded(line) or line.count("%") != 2:
        return
    if re.search(
        r"\b(?:up to|estimated|expected|theoretical|projected|but|if|predicted)\b", line, re.I
    ):
        return
    if m := LOWER.search(line):
        rows = [
            Reduction(m[3].lower(), m[2], "approximately " if m[1] else "", None, prefix[1], quote),
            Reduction(m[5].lower(), m[4], "on average " if m[6] else "", None, prefix[1], quote),
        ]
    elif m := ORDERED.search(line):
        scopes = [m[i].lower() for i in (4, 5)]
        if scopes[0] == scopes[1] or not all(k in SCOPES for k in scopes):
            return
        rows = [
            Reduction(m[1].lower(), m[i], "", scope, prefix[1], quote)
            for i, scope in enumerate(scopes, 2)
        ]
    else:
        return
    if all(0 < float(row.value) <= 100 for row in rows):
        return rows


def paired_story(d, rows):
    a, b = rows
    measure = METRICS[a.metric]
    x, y = [r.value.replace(".", ",") + "%" for r in rows]
    if a.scope:
        result = f"{measure.name} bajó un {x} en los datos de {SCOPES[a.scope]} y un {y} en los de {SCOPES[b.scope]}."
        title, context, use = measure.question, measure.meaning, measure.use
    else:
        other = METRICS[b.metric]
        title = "¿Qué recursos ahorró el sistema?"
        result = (
            ("En promedio, " if b.qualifier else "")
            + measure.name.lower()
            + " bajó "
            + QUALIFIERS[a.qualifier]
            + x
            + " y "
            + other.name.lower()
            + " un "
            + y
            + "."
        )
        result = result[0].upper() + result[1:]
        context = other.meaning
        use = other.use
    return dict(
        title=title,
        short=title,
        summary=result,
        simple=result,
        fact=result,
        context=context,
        use=use,
        limit="La comparación depende de la referencia elegida. El ahorro no mide la calidad de las respuestas.",
        evidence=[d.primary.title, a.quote],
        extractive=True,
        family=a.metric + "/paired",
    )


def render(d):
    for quote in re.split(r"(?<=[.!?])\s+", d.primary.text):
        if not quote or quote not in d.passage:
            continue
        if rows := paired(quote):
            return paired_story(d, rows)
        if attempt := first_attempt(quote):
            a, b = (v.replace(".", ",") for v in (attempt.before, attempt.after))
            title = "¿Cuántas tareas se resolvieron al primer intento?"
            result = f"La proporción de tareas resueltas al primer intento pasó del {a}% al {b}%."
            return dict(
                title=title,
                short=title,
                summary=result,
                fact=result,
                simple=result,
                context="Cada respuesta se evalúa por separado, sin elegir la mejor de varias opciones.",
                use="Podría orientar la elección de un sistema cuando solo hay tiempo para una respuesta.",
                limit="Es una estimación para las tareas de esta prueba. No mide el beneficio de volver a intentarlo.",
                evidence=[d.primary.title, attempt.quote],
                extractive=True,
                family="pass/first",
            )
        if not (rows := extract(quote)):
            continue
        if d.passage.count("%") > len(rows):
            continue
        first = rows[0]
        measure = METRICS[first.metric]
        values = [QUALIFIERS[r.qualifier] + r.value.replace(".", ",") + "%" for r in rows]
        summary = f"{measure.name} bajó {values[0]}"
        limit = "La reducción corresponde a las condiciones de la prueba."
        if len(rows) == 2:
            unit = "prueba" if first.scope != rows[1].scope else "comparación"
            summary += f" en la primera {unit} y {values[1]} en la segunda"
            limit = "Cada cifra corresponde a una " + unit + " distinta, en el orden del original."
        if any(r.qualifier == "up to " for r in rows):
            limit += " Un máximo no indica el ahorro habitual."
        summary += "."
        key = next((k for k, v in MEASURES.items() if measure is v), first.metric)
        story = dict(
            title=measure.question,
            short=measure.question,
            summary=summary,
            fact=summary,
            simple=summary,
            context=measure.meaning,
            use=measure.use,
            limit=limit,
            evidence=[d.primary.title, quote],
            extractive=True,
            family=key + "/scoped",
        )
        return contextualize(d, story)
