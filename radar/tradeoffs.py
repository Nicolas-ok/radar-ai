"""Read explicitly paired measurements without inferring missing baselines or units."""

import re
from decimal import Decimal

from .i18n import number, tr

_N = r"(?:0|[1-9]\d?)(?:\.\d+)?|100(?:\.0+)?"
_SET = r"[A-Za-z][A-Za-z0-9_-]{1,39}"
_RESOURCE = (
    r"(?:(?:vision-language |language )?model |api )?calls|latency|inference time|memory usage"
)
_METRIC = r"success[- ]rate|accuracy|recall|precision"
_UNIT = r"%| percentage points| pp"
_RATES = re.compile(
    rf"^On ({_SET}), [\w -]{{1,60}} (?:improves?|improved|increases?|increased|raises?|raised) "
    rf"({_METRIC}) from ({_N})% to ({_N})%\.$",
    re.I,
)
_DELTA = re.compile(
    rf"\b(?:improves?|improved|increased|increases|raises|raised) "
    rf"([A-Z][A-Za-z0-9_-]{{1,39}})(?: (subproblem|task|test))? "
    rf"({_METRIC}) by ({_N}) percentage points,? from ({_N})% to ({_N})%"
    r"(?:,? (?:across|with gains across) [\w ,/-]+)?\.$"
)
_PAIR = re.compile(
    rf"\b(?:cuts?|reduces?|reduced) (?P<resource>{_RESOURCE}) by ({_N})% on ({_SET}) "
    rf"and ({_N})% on ({_SET}), with ({_METRIC}) (?:decreases|drops|losses) of "
    rf"({_N}) and ({_N}) (?:percentage points|pp), respectively\.$",
    re.I,
)
_SINGLE = re.compile(
    rf"^On ({_SET}), [\w -]{{1,60}} (?:cuts?|reduces?|reduced) ({_RESOURCE}) by ({_N})% "
    rf"(?:while|but) (?:lowering|reducing|lowered|reduced|reduces) ({_METRIC}) by ({_N})({_UNIT})\.$",
    re.I,
)
_LEVEL = re.compile(
    rf"\b(?:solves?|resolves?|solved|resolved) ({_N})% of (tasks|issues|problems) on "
    rf"({_SET}(?: [A-Z][a-z]{{2,18}})?), outperforming (the (?:best |strongest )?baseline|"
    rf"the model trained on data filtered by the (?:best|strongest) baseline) by ({_N})({_UNIT})\.$",
    re.I,
)
_RUNTIME = re.compile(
    rf"^Compared with (?:a |the )?(high-resolution|uniformly fine numerical|full-resolution) reference, "
    rf"(excavation|simulation|rendering) runtime decreases by ({_N})%, with a ({_N})% "
    rf"final (volume|bucket-load|mass) difference\.$",
    re.I,
)

_ES = {
    "calls": "llamadas",
    "latency": "latencia",
    "inference time": "tiempo de inferencia",
    "memory usage": "uso de memoria",
    "success rate": "tasa de éxito",
    "accuracy": "exactitud",
    "recall": "sensibilidad",
    "precision": "precisión",
    "tasks": "tareas",
    "issues": "incidencias",
    "problems": "problemas",
    "excavation": "excavación",
    "simulation": "simulación",
    "rendering": "renderizado",
    "volume": "volumen",
    "bucket-load": "carga del cucharón",
    "mass": "masa",
}


def _es(value):
    key = value.lower().replace("success-rate", "success rate")
    if key.endswith(" calls"):
        return "llamadas a la API" if key.startswith("api") else "llamadas al modelo"
    return _ES[key]


def _unit(unit):
    return "%" if unit == "%" else tr(" puntos porcentuales", " percentage points")


def tradeoff(sentence, passage):
    rates = _RATES.fullmatch(sentence)
    delta = _DELTA.search(sentence)
    if rates or delta:
        gain = ""
        if delta:
            name, scope, metric, value, before, after = delta.groups()
            if Decimal(after) - Decimal(before) != Decimal(value):
                return None
            if scope:
                subject = {"subproblem": "subproblemas", "task": "tareas", "test": "pruebas"}[scope]
                name = tr(f"{subject} de {name}", f"{name} {scope}s")
            gain = tr(f" (+{number(value)} puntos porcentuales)", f" (+{value} percentage points)")
        else:
            name, metric, before, after = rates.groups()
        if float(before) >= float(after) or re.search(
            r"\b(?:however|but|although|despite|whereas|while|trade-off|at the cost)\b", passage
        ):
            return None
        return (
            tr(f"Mejora en {_es(metric)} en {name}", f"Higher {metric} on {name}"),
            tr(
                f"En {name}, la {_es(metric)} pasó de {number(before)}% a {number(after)}%{gain}.",
                f"On {name}, {metric} rose from {before}% to {after}%{gain}.",
            ),
            tr("Ambas tasas corresponden a la misma prueba.", "Both rates refer to the same test."),
            tr(
                "Contrastá el resultado con una prueba en tus datos.",
                "Check the result against a test on your data.",
            ),
            tr(
                f"Son tasas observadas en {name}. La diferencia entre ellas se mide en puntos porcentuales.",
                f"The difference between the rates on {name} is measured in percentage points.",
            ),
        )
    if m := _PAIR.search(sentence):
        resource, one, left, two, right, metric, x, y = m.groups()
        if left.lower() == right.lower() or not all(float(v) > 0 for v in (one, two, x, y)):
            return None
        a, b, c, d = map(number, (one, two, x, y))
        summary = tr(
            f"{left} · {_es(resource)} −{a}%, {_es(metric)} −{c} puntos porcentuales. "
            f"{right} · {_es(resource)} −{b}%, {_es(metric)} −{d} puntos porcentuales.",
            f"{left} · {resource} −{a}%, {metric} −{c} percentage points. "
            f"{right} · {resource} −{b}%, {metric} −{d} percentage points.",
        )
        limit = tr(
            "Cada par corresponde a una prueba distinta. La caída de calidad está en puntos porcentuales.",
            "Each pair belongs to a separate test. Quality losses are in percentage points.",
        )
    elif m := _SINGLE.fullmatch(sentence):
        name, resource, amount, metric, loss, unit = m.groups()
        if not float(amount) or not float(loss):
            return None
        summary = tr(
            f"En {name} bajaron dos medidas. El ahorro en {_es(resource)} fue del {number(amount)}% y la pérdida en {_es(metric)} fue de {number(loss)}{_unit(unit)}.",
            f"On {name}, {resource} fell by {number(amount)}% while {metric} fell by {number(loss)}{_unit(unit)}.",
        )
        limit = tr(
            f"La comparación corresponde a {name}. No establece que la pérdida sea aceptable en otra tarea.",
            f"This comparison covers {name}. It does not establish an acceptable loss for other tasks.",
        )
    elif m := _LEVEL.search(sentence):
        value, task, name, base, delta, unit = m.groups()
        if not float(value) or not float(delta) or (unit != "%" and float(delta) > float(value)):
            return None
        article = "los" if task.lower() == "problems" else "las"
        ref = (
            "al modelo entrenado con datos filtrados por la mejor referencia"
            if "trained" in base.lower()
            else "a la referencia evaluada"
        )
        return (
            tr(f"Resolución de {_es(task)} en {name}", f"{task.capitalize()} solved on {name}"),
            tr(
                f"En {name} resolvió el {number(value)}% de {article} {_es(task)}. La ventaja frente {ref} fue de {number(delta)}{_unit(unit)}.",
                f"On {name}, the system solved {value}% of {task}, beating {base} by {delta}{_unit(unit)}.",
            ),
            tr(
                "La tasa de resolución indica cuántos casos se resolvieron. La ventaja mide la diferencia entre métodos.",
                "The solve rate describes completed cases. The gain compares methods.",
            ),
            tr(
                "Compará los métodos en tareas similares a las tuyas.",
                "Compare the methods on tasks like yours.",
            ),
            tr(
                "La ventaja está expresada como cambio relativo.",
                "The reported gain is relative.",
            )
            if unit == "%"
            else tr(
                "La diferencia está en puntos porcentuales.", "The gap is in percentage points."
            ),
        )
    elif m := _RUNTIME.fullmatch(sentence):
        ref, task, saving, error, quantity = m.groups()
        if not float(saving) or not float(error):
            return None
        return (
            tr(f"Tiempo y desviación en {_es(task)}", f"Runtime and deviation in {task}"),
            tr(
                f"Frente a una referencia de alta resolución, el tiempo de {_es(task)} bajó {number(saving)}%. La diferencia final de {_es(quantity)} fue del {number(error)}%.",
                f"Against a {ref} reference, {task} runtime fell {saving}%. Final {quantity} differed by {error}%.",
            ),
            tr(
                "El ahorro de tiempo viene acompañado de una diferencia en el resultado.",
                "The time saving comes with a difference in the result.",
            ),
            tr(
                "Comprobá si la diferencia cabe dentro de tu tolerancia.",
                "Check whether the difference is within your tolerance.",
            ),
            tr(
                "La diferencia describe esa magnitud final. No mide el error de todo el proceso.",
                "The difference describes the final quantity. It does not measure error throughout the process.",
            ),
        )
    else:
        return None
    return (
        tr(f"Menos {_es(resource)}, menor {_es(metric)}", f"Lower {resource}, lower {metric}"),
        summary,
        tr(
            "El ahorro tiene un costo en la calidad del resultado.",
            "The saving comes at a cost in result quality.",
        ),
        tr(
            "Compará el ahorro con la pérdida que admite tu tarea.",
            "Compare the saving with the loss your task can tolerate.",
        ),
        limit,
    )
