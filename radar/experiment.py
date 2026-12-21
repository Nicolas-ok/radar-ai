"""Task-bound readings of complete, cited experimental results."""

import re

from .conditions import _UNCERTAIN
from .evidence import passages, research_card
from .i18n import number, tr

_P = r"((?:[1-9]?\d)(?:\.\d+)?|100)%"
_ID = r"([A-Za-z][\w.-]{0,35})"
_DROP = r"(?:reduc(?:e[sd]?|ing)|cut[s]?|lower(?:ed|s)?)"
_FORECAST = re.compile(
    r"\b(?:project(?:ed|s|ions?)?|predict(?:ed|s)?|estimate[ds]?|expected|hypothetical|if|unless|would|anticipated|forecast)\b",
    re.I,
)
_CAUTION = re.compile(
    r"\b(?:however|but|except|although|despite|worse|failed|fails|failure to|disappears?|revers\w*|degrad(?:e[ds]?|ing|ation(?! strategy))|no improvement|insignificant|not (?:statistically )?significant|loss of|declined|collapsed?)\b",
    re.I,
)
_CALLS = re.compile(
    rf"^{_ID} match(?:es|ed) {_ID} accuracy (?:while using|with) {_P} fewer (?:(?:LLM|model|API) )?calls on {_ID} and {_P} fewer (?:calls )?on {_ID}\.$",
    re.I,
)
_DEVICES = re.compile(
    rf"\bup to {_P} higher throughput than [\w -]+compilers on ([\w-]+(?: [A-Z0-9]+)?) and up to {_P} on ([\w-]+(?: [A-Z0-9]+)?)(?=[,.])"
)
_TASKS = {
    "script generation success": ("éxito en la generación de scripts", "script generation success"),
    "intent accuracy": ("acierto al identificar la intención", "intent accuracy"),
    "full-match intent accuracy": ("coincidencia exacta de la intención", "exact intent match"),
    "tool selection accuracy": ("acierto al elegir herramientas", "tool selection accuracy"),
    "test pass rate": ("proporción de pruebas superadas", "test pass rate"),
    "retrieval accuracy": ("acierto en la recuperación de información", "retrieval accuracy"),
    "code generation success": ("éxito en la generación de código", "code generation success"),
}
_TRANSITION = re.compile(
    rf"\b(?:improve[sd]?|raise[sd]?|increase[sd]?|boost(?:s|ed)?) ({'|'.join(_TASKS)}) from {_P} to {_P}(?=[.,; ]|$)",
    re.I,
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _card(d, quotes, title, summary, use, limit):
    scope = re.search(r"\b([1-9]\d*) (queries|scenarios|evaluation configurations)\b", quotes[0])
    context = tr("Comparación informada por los autores.", "Comparison reported by the authors.")
    if scope:
        n, kind = scope.groups()
        label = {
            "queries": "consultas",
            "scenarios": "escenarios",
            "evaluation configurations": "configuraciones",
        }[kind]
        context = tr(f"Evaluación con {n} {label}.", f"Evaluation with {n} {kind}.")
    return research_card(d, quotes, title, summary, context, use, limit)


def _budgets(d, quotes):
    rows = []
    for q in quotes:
        match = _CALLS.fullmatch(q)
        if not match:
            if re.search(r"matches? .*accuracy .*fewer .*calls", q, re.I):
                return
            continue
        model, base, a, x, b, y = match.groups()
        if x == y or model == base or min(float(a), float(b)) <= 0:
            return
        rows.append((q, model, base, a, x, b, y))
    if not rows or len(rows) > 2 or len({r[1] for r in rows}) != len(rows):
        return
    statements = []
    for _, model, base, a, x, b, y in rows:
        statements.append(
            tr(
                f"{model} igualó la exactitud de {base} con un {number(a)}% menos de llamadas en {x} y un {number(b)}% menos en {y}.",
                f"{model} matched {base} accuracy with {a}% fewer calls on {x} and {b}% fewer on {y}.",
            )
        )
    return _card(
        d,
        [r[0] for r in rows],
        tr(
            "Menos llamadas al modelo con la misma exactitud observada",
            "Fewer model calls at the same observed accuracy",
        ),
        " ".join(statements),
        tr(
            "Compará el ahorro por tarea antes de fijar el presupuesto de llamadas.",
            "Compare savings by task before setting a call budget.",
        ),
        tr(
            "La igualdad observada se limita a las pruebas citadas.",
            "The observed match is limited to the cited tests.",
        ),
    )


def _bounded(d, q, following):
    line = q.lower()
    sim = re.search(r"\b(?:simulation|simulated|simulations)\b", line)
    m = re.search(rf"\b{_DROP} measured per-turn tool tokens by {_P}(?=[ .,(])", line)
    if (
        sim
        and m
        and following
        and re.search(r"\bprojections?\b", following[0], re.I)
        and re.search(r"\b(?:not measured|not observed)\b", following[0], re.I)
    ):
        return _card(
            d,
            [q, following[0]],
            tr(
                "Tokens de herramientas por turno en simulación",
                "Tool tokens per turn in simulation",
            ),
            tr(
                f"En simulación, los tokens de herramientas por turno se redujeron un {number(m[1])}%. Los autores separan esta medición de las proyecciones.",
                f"In simulation, tool tokens per turn fell by {m[1]}%. The authors distinguish this measurement from projections.",
            ),
            tr(
                "Medí los tokens que ocupan las herramientas en cada turno.",
                "Measure tool tokens for each turn.",
            ),
            tr(
                "El ahorro de tokens no demuestra menor latencia ni costo en producción.",
                "Token savings do not establish lower production cost or latency.",
            ),
        )
    m = re.search(
        rf"\b{_DROP} cumulative regret by {_P} on {_ID} relative to (?:pure )?{_ID}\.$", q, re.I
    )
    if (
        m
        and re.search(r"\b(?:task-)?specific prompt\b", line)
        and following
        and re.search(
            r"\bgeneric [\w -]*prompt[\w -]* increase[sd] regret on both environments\.",
            following[0],
            re.I,
        )
    ):
        n, task, base = m.groups()
        return _card(
            d,
            [q, following[0]],
            tr(
                "Cómo cambia el resultado al elegir la instrucción",
                "How the prompt changes the result",
            ),
            tr(
                f"En {task}, la instrucción específica redujo el arrepentimiento acumulado un {number(n)}% frente a {base}. Con instrucciones genéricas aumentó en ambos entornos.",
                f"On {task}, the specific prompt reduced cumulative regret by {n}% versus {base}. With generic prompts, regret rose in both environments.",
            ),
            tr(
                "Probá ambas instrucciones en la misma tarea.",
                "Test both prompts on the same task.",
            ),
            tr(
                "La mejora cuantificada corresponde a un solo entorno.",
                "The quantified improvement applies to one environment.",
            ),
        )
    m = re.search(
        r"\btracking-error reductions of (\d+) and (\d+) percentage points, respectively\.$", line
    )
    if (
        m
        and "short and matched memory regimes" in line
        and all(0 < int(n) <= 100 for n in m.groups())
    ):
        for i, extra in enumerate(following[:2]):
            if not re.fullmatch(
                r"In the long memory regime, (?:however, )?the advantage disappears\.", extra, re.I
            ):
                continue
            a, b = m.groups()
            summary = tr(
                f"Con memoria corta el error de seguimiento bajó {a} puntos porcentuales y con memoria ajustada bajó {b} puntos porcentuales. Con memoria larga desapareció la ventaja.",
                f"Tracking error fell by {a} percentage points with short memory and {b} percentage points with matched memory. The advantage disappeared with long memory.",
            )
            evidence = [q, extra]
            if i + 1 < len(following) and re.search(
                r"^(?:[1-9]\d*|one|two|three|four|five|six|seven|eight|nine|ten) "
                r"(?:out of (?:\d+|[a-z]+) )?training runs? (?:show(?:s|ed)?|exhibited) "
                r"(?:either )?(?:divergence|collapse)\b",
                following[i + 1],
                re.I,
            ):
                evidence.append(following[i + 1])
                summary += tr(
                    " También hubo fallos de entrenamiento.", " Some training runs also failed."
                )
            return _card(
                d,
                evidence,
                tr("Cuánta memoria usar en un controlador", "Choosing controller memory length"),
                summary,
                tr(
                    "Comprobá la estabilidad con distintos historiales.",
                    "Check stability across history lengths.",
                ),
                tr(
                    "No extrapoles la mejora a historiales largos.",
                    "Do not extrapolate to longer histories.",
                ),
            )


def _single(d, q):
    line = q.lower()
    m = _TRANSITION.search(line)
    if m:
        metric, a, b = m.groups()
        if float(a) >= float(b):
            return
        label = tr(*_TASKS[metric])
        article = "La" if label.startswith(("coincidencia", "proporción")) else "El"
        title = label[0].upper() + label[1:]
        summary = tr(
            f"{article} {label} pasó del {number(a)}% al {number(b)}%.",
            f"{title} went from {a}% to {b}%.",
        )
        if metric == "script generation success":
            limit = tr(
                "Generar el script no garantiza que la prueba se ejecute correctamente.",
                "Generating the script does not guarantee a successful test run.",
            )
        else:
            limit = tr(
                "La cifra mide solo esta etapa del proceso.",
                "The figure measures this stage alone.",
            )
        return _card(
            d,
            [q],
            title,
            summary,
            tr(
                "Evaluá este paso por separado del resultado final.",
                "Evaluate this step separately from the final outcome.",
            ),
            limit,
        )
    maxima = re.search(
        rf"\bimprove[sd]? accuracy by up to {_P} over [\w -]+baselines? while reducing inference cost by up to {_P}\.$",
        line,
    )
    if maxima and "code-generation" in line:
        a, b = maxima.groups()
        title = tr(
            "Exactitud y costo de inferencia al generar código",
            "Accuracy and inference cost in code generation",
        )
        if "mathematical reasoning" in line:
            title = tr(
                "Exactitud y costo en matemáticas y generación de código",
                "Accuracy and cost in math and code generation",
            )
        return _card(
            d,
            [q],
            title,
            tr(
                f"Frente a los métodos de referencia se observó una mejora de hasta un {number(a)}% en exactitud. El costo de inferencia se redujo hasta un {number(b)}%.",
                f"Accuracy improved by up to {a}% over the baselines. Inference cost fell by up to {b}%.",
            ),
            tr("Medí el costo a igual nivel de exactitud.", "Measure cost at matched accuracy."),
            tr(
                "Los dos máximos podrían corresponder a pruebas distintas.",
                "The two maxima may come from different tests.",
            ),
        )
    m = _DEVICES.search(q)
    if m:
        a, x, b, y = m.groups()
        if x.lower() == y.lower():
            return
        return _card(
            d,
            [q],
            tr("Rendimiento del compilador según el hardware", "Compiler throughput by hardware"),
            tr(
                f"Frente a otros compiladores, el rendimiento mejoró hasta un {number(a)}% en {x} y hasta un {number(b)}% en {y}.",
                f"Compared with other compilers, throughput improved by up to {a}% on {x} and up to {b}% on {y}.",
            ),
            tr(
                "Probá el compilador en el equipo de destino.",
                "Test the compiler on your target hardware.",
            ),
            tr(
                "Cada máximo corresponde a un equipo distinto.",
                "Each maximum belongs to a different device.",
            ),
        )
    m = re.search(rf"\b{_DROP} monthly token consumption by {_P}(?:--|–| to ){_P}(?=[ .,])", line)
    if m and float(m[1]) < float(m[2]) and re.search(r"periodic (?:agent )?tasks", line):
        a, b = m.groups()
        return _card(
            d,
            [q],
            tr(
                "Consumo mensual de tokens en tareas periódicas",
                "Monthly token use for periodic tasks",
            ),
            tr(
                f"El ahorro mensual de tokens estuvo entre el {number(a)}% y el {number(b)}% en las tareas periódicas evaluadas.",
                f"Monthly token savings ranged from {a}% to {b}% on the periodic tasks tested.",
            ),
            tr(
                "Probá primero con rutinas estables y repetibles.",
                "Start with stable, repeatable routines.",
            ),
            tr(
                "El intervalo mide ahorro de tokens, no éxito de ejecución.",
                "The range measures token savings, not execution success.",
            ),
        )


def describe(d):
    if d.status != "eligible" or not d.score:
        return
    text = d.primary.text
    windows = [(text[a:b], b) for a, b in passages(d)]
    first_call = next((b - len(q) for q, b in windows if _CALLS.fullmatch(q)), None)
    if (
        first_call is not None
        and not _CAUTION.search(text[first_call:])
        and (comparison := _budgets(d, [q for q, _ in windows]))
    ):
        return comparison
    for quote, end in windows:
        if (
            ("%" not in quote and "percentage points" not in quote)
            or _UNCERTAIN.search(quote.lower())
            or _FORECAST.search(quote)
        ):
            continue
        tail = text[end:].strip()
        if result := _bounded(d, quote, _SENTENCE.split(tail) if tail else []):
            return result
        if _CAUTION.search(quote + " " + tail) or re.search(r"\bsimulat\w+\b", quote, re.I):
            continue
        if result := _single(d, quote):
            return result


def unresolved(d):
    return any(_TRANSITION.search(d.primary.text[a:b]) for a, b in passages(d))
