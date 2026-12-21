"""Read linked comparisons only when a single cited sentence supplies both scopes."""

import re

from .conditions import _UNCERTAIN
from .evidence import passages, research_card
from .i18n import number, tr

_P = r"((?:0|[1-9]\d?)(?:\.\d+)?|100)%"
_CHANGE = rf"from {_P} to {_P}"
_REF = r"(?:relative to|compared (?:with|to)|versus)"
_DOWN = r"(?:reduce[sd]|reducing|decrease[sd]|decreasing|lower(?:s|ed))"
_UP = r"(?:improve[sd]|increase[sd]|rose|rises)"
_RISK = re.compile(
    r"\b(?:earlier studies|previous studies|prior studies|although|despite|deteriorated|failed|fails|unlikely|simulated only|hypothetical|aims?|if|unless|except|negligible|insignificant|previously|expected|predicts?|potentially)\b"
)
_ADVERSE = re.compile(
    r"\b(?:however|although|but|despite|whereas|except|worse|degrad\w+|losses|failed|not significant|trade.off|declin\w+|dropped|fell)\b",
    re.I,
)


# Require an explicit reference per clause. Never copy one across a conjunction.
_BASES = {
    "manual review": "a la revisión manual",
    "the previous model": "al modelo anterior",
    "the baseline": "al método de referencia",
    "the original model": "al modelo original",
    "the uncompressed model": "al modelo sin comprimir",
    "the full model": "al modelo completo",
    "the default configuration": "a la configuración predeterminada",
}
_PAIR_METRICS = {
    "accuracy": "la exactitud",
    "precision": "la precisión",
    "latency": "la latencia",
    "error rate": "la tasa de error",
    "memory usage": "el uso de memoria",
    "token usage": "el consumo de tokens",
    "training time": "el tiempo de entrenamiento",
    "throughput": "el rendimiento",
    "success rate": "la tasa de éxito",
}
_CLAUSE = (
    rf"(increase[sd]|reduce[sd]|decrease[sd]) ({'|'.join(_PAIR_METRICS)}) by {_P} "
    rf"{_REF} ({'|'.join(_BASES)})"
)
_PAIR = re.compile(rf"\b{_CLAUSE},? (and|but|while) {_CLAUSE}\.$")


def paired_metrics(line):
    match = _PAIR.search(line)
    if not match or match[2] == match[7] or line.count("%") != 2:
        return

    def clause(verb, metric, value, base):
        direction = (
            tr("aumentó", "increased") if verb.startswith("increase") else tr("bajó", "decreased")
        )
        return tr(
            f"{_PAIR_METRICS[metric]} {direction} un {number(value)}% frente {_BASES[base]}",
            f"{metric} {direction} by {value}% compared with {base}",
        )

    left = clause(*match.groups()[:4])
    right = clause(*match.groups()[5:])
    join = tr(", pero ", ", but ") if match[5] == "but" else tr(" y ", " and ")
    return (
        tr(
            f"{_PAIR_METRICS[match[2]]} y {_PAIR_METRICS[match[7]]}", f"{match[2]} and {match[7]}"
        ).capitalize(),
        left.capitalize() + join + right + ".",
        tr(
            "Compará cada cambio con su propia referencia.",
            "Check each change against its own baseline.",
        ),
    )


def linked(line):
    # The order of the two settings matters. Do not infer transfer from one test alone.
    m = re.search(
        rf"\bsuccess(?: rate)? {_UP} {_CHANGE} in simulation and {_CHANGE} (?:in the real world|on hardware)\.$",
        line,
    )
    if m:
        a, b, c, d = m.groups()
        if float(a) >= float(b) or float(c) >= float(d):
            return
        return (
            tr(
                "Éxito en simulación y en pruebas físicas",
                "Success in simulation and physical trials",
            ),
            tr(
                f"En simulación, el éxito pasó del {number(a)}% al {number(b)}%. En el mundo real pasó del {number(c)}% al {number(d)}%.",
                f"Success went from {a}% to {b}% in simulation. In the real world it went from {c}% to {d}%.",
            ),
            tr(
                "Compará ambos entornos antes de estimar el rendimiento real.",
                "Compare both settings before estimating real-world performance.",
            ),
        )
    m = re.search(
        rf"\b{_UP} average task success by {_P} and {_DOWN} interventions per (mission|task|episode) by {_P} {_REF} ([\w -]+baselines?)(?:, while running in real[- ]time on [\w -]+)?\.$",
        line,
    )
    if m:
        a, unit, b, _ = m.groups()
        es = {"mission": "misión", "task": "tarea", "episode": "episodio"}[unit]
        return (
            tr(
                "Tareas completadas y necesidad de intervención",
                "Task completion and intervention needs",
            ),
            tr(
                f"Frente a los métodos de referencia, el éxito medio aumentó un {number(a)}% y las intervenciones por {es} bajaron un {number(b)}%.",
                f"Against the reference methods, average task success improved by {a}% and interventions per {unit} fell by {b}%.",
            ),
            tr(
                "Evaluá cuánta supervisión requiere completar la tarea.",
                "Assess how much supervision the task requires.",
            ),
        )
    m = re.search(
        rf"\b{_DOWN} average detection rates? {_CHANGE} {_REF} conventional methods\.$", line
    )
    if m and re.search(r"\bmutation (?:strategy|method|approach)\b", line):
        a, b = m.groups()
        if float(a) <= float(b):
            return
        return (
            tr(
                "Qué detectan las pruebas al cambiar las mutaciones",
                "What tests detect when mutations change",
            ),
            tr(
                f"Al cambiar cómo se generan las mutaciones, la detección media pasó del {number(a)}% con métodos convencionales al {number(b)}% con el método propuesto.",
                f"Changing how mutations were generated lowered average detection from {a}% with conventional methods to {b}% with the proposed method.",
            ),
            tr(
                "Una detección menor no demuestra que haya menos defectos.",
                "Lower detection does not establish fewer defects.",
            ),
        )


def tokens(line):
    m = re.search(
        rf"\bmatch(?:es|ed) the strongest ([\w-]+) baseline in aggregate success while reducing visible tools from ([1-9]\d*) to (one|two|[1-9]\d*) per step and reducing token usage by (about |approximately |){_P} {_REF} all[- ]tools exposure\.$",
        line,
    )
    if m:
        ref, start, end, approx, n = m.groups()
        end = {"one": "1", "two": "2"}.get(end, end)
        if int(start) <= int(end):
            return
        approx = tr("cerca de ", "about ") if approx else ""
        return (
            tr(
                "Menos herramientas visibles por paso del agente",
                "Fewer visible tools per agent step",
            ),
            tr(
                f"Con {end} en vez de {start} herramientas por paso, el consumo de tokens bajó {approx}un {number(n)}% frente a mostrar todas las herramientas. El éxito agregado igualó al de otra referencia, la mejor de tipo {ref}.",
                f"Showing {end} instead of {start} tools per step cut token use by {approx}{n}% versus showing all tools. Aggregate success matched the strongest {ref} baseline.",
            ),
            tr(
                "El ahorro y el éxito se midieron contra referencias distintas.",
                "Savings and success use different baselines.",
            ),
        )
    m = re.search(
        rf"\b{_DOWN} token usage by (?:over|more than) {_P} {_REF} unguided (?:open-ended )?reasoning,? and achieve[sd] competitive performance (?:to|against|with) more expensive alternatives across [\w -]+benchmarks?(?:, setting a new state of the art on one)?\.$",
        line,
    )
    if m:
        n = m[1]
        return (
            tr("Consumo de tokens al guiar el razonamiento", "Token use with guided reasoning"),
            tr(
                f"El ahorro de tokens superó el {number(n)}% frente al razonamiento sin guía. El rendimiento fue competitivo frente a alternativas más costosas.",
                f"The method used over {n}% fewer tokens than unguided reasoning. Performance was competitive against more expensive alternatives.",
            ),
            tr(
                "Verificá la calidad frente al mismo método antes de estimar el ahorro.",
                "Check quality against the same baseline before estimating savings.",
            ),
        )
    m = re.search(
        rf"\bsemantic stopper {_DOWN} operational tokens by {_P} {_REF} (?:max_iterations|a fixed iteration cap) at parity quality (\([^()]+\)), whereas the (?:full )?quality-gated variant (?:is|was) counter-productive because its per-round judging dominates cost\.$",
        line,
    )
    if m:
        n = m[1]
        return (
            tr("Cuándo detener las iteraciones de un agente", "When to stop agent iterations"),
            tr(
                f"El criterio semántico redujo un {number(n)}% los tokens operativos frente al límite fijo de iteraciones. Los autores informan calidad similar, pero evaluar la calidad en cada ronda resultó contraproducente por su costo.",
                f"Semantic stopping reduced operational tokens by {n}% versus a fixed iteration cap. The authors report similar quality, but judging quality in each round was counterproductive due to cost.",
            ),
            tr(
                "Contá también los tokens de evaluación. Una calidad similar en esta prueba no garantiza equivalencia.",
                "Include evaluation tokens. Similar quality in this test does not establish equivalence.",
            ),
        )


def combined(d):
    if not d.score or d.status != "eligible":
        return
    text = d.primary.text
    for start, end in passages(d):
        quote = text[start:end]
        line = quote.lower()
        if "%" not in line or _UNCERTAIN.search(line) or _RISK.search(line):
            continue
        if _ADVERSE.search(text[end:]) or re.search(
            r"\b(?:except|but|whereas|however)\b", line.split("%", 1)[0]
        ):
            continue
        result = paired_metrics(line) or linked(line) or tokens(line)
        if not result:
            continue
        title, summary, use = result
        subject = d.primary.title.lower() + " " + line
        if "mutation " in line and not re.search(r"\b(?:software|code|test suites?)\b", subject):
            continue
        if "in simulation" in line and "bimanual" in subject:
            title = tr(
                "Manipulación con dos brazos en simulación y en pruebas físicas",
                "Bimanual manipulation in simulation and physical trials",
            )
        elif "in simulation" in line and "robot manipulation" in subject:
            title = tr(
                "Manipulación robótica en simulación y en el mundo real",
                "Robot manipulation in simulation and the real world",
            )
        if "interventions per mission" in line and "navigation" in subject:
            title = tr(
                "Navegación con menos intervenciones por misión",
                "Navigation with fewer interventions per mission",
            )
        if "unguided" in line and "factuality" in subject:
            title = tr(
                "Consumo de tokens al verificar afirmaciones", "Token use when checking claims"
            )
        scope = re.search(r"\b(\d+)(-question test split| tasks| real-world environments)\b", line)
        context = tr(
            "Resultados del experimento descrito por los autores.",
            "Results from the authors’ experiment.",
        )
        if scope:
            n, kind = scope.groups()
            context = {
                " tasks": tr(f"Prueba con {n} tareas.", f"Test with {n} tasks."),
                "-question test split": tr(
                    f"Prueba con {n} preguntas.", f"Test with {n} questions."
                ),
                " real-world environments": tr(
                    f"La evaluación incluyó {n} entornos reales.",
                    f"The evaluation included {n} real-world environments.",
                ),
            }[kind]
        limit = tr(
            "Los resultados corresponden a estas condiciones de prueba.",
            "Results apply to these test conditions.",
        )
        return research_card(d, [quote], title, summary, context, use, limit)
