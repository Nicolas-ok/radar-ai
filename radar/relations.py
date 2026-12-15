"""Read a single, attributed relation when the primary grammar abstains."""

import re

from .english import measurement
from .i18n import english, tr
from .i18n import label as translated
from .plain import CONFLICT, MEASURES, TASKS, UNSURE, Finding, Measure, N, notation

# Unit and denominator belong to the metric, not to the number.
RATES = {
    "accuracy": "accuracy",
    "correctness": "accuracy",
    "fraction of correct answers": "accuracy",
    "percentage of correct answers": "accuracy",
    "pass rate": "pass",
    "success rate": "success rate",
    "error rate": "error rate",
    "solved share": "solved",
    "solve rate": "solved",
    "fraction of problems solved": "solved",
}
RESOURCES = {
    "job completion time": "runtime",
    "execution time": "runtime",
    "running time": "runtime",
    "runtime": "runtime",
    "wall-clock time": "runtime",
    "inference latency": "latency",
    "response latency": "latency",
    "inference time": "latency",
    "response time": "latency",
    "latency": "latency",
    "training time": "training time",
    "peak memory consumption": "peak memory",
    "peak memory usage": "peak memory",
    "peak memory": "peak memory",
    "memory usage": "memory",
    "energy use": "energy consumption",
    "energy consumption": "energy consumption",
    "cost": "cost",
    "time per token": "token_time",
    "false negative rate": "missed",
    "mean absolute error": "distance",
    "mae": "distance",
}
MORE = {
    "wins": Measure(
        "Victorias",
        "¿En cuántas pruebas ganó el modelo?",
        "Contar las pruebas ganadas permite ver si la ventaja se repite.",
        "Podría ayudar a elegir qué métodos comparar con datos propios.",
    ),
    "pass": Measure(
        "La proporción de pruebas superadas",
        "¿Cuántas pruebas superó el sistema?",
        "El resultado depende de los requisitos que debe cumplir cada intento.",
        "Podría orientar la revisión de los casos que todavía no cumplen los requisitos.",
    ),
    "solved": Measure(
        "La proporción de problemas resueltos",
        "¿Cuántos problemas pudo resolver?",
        "Resolver más problemas con los mismos recursos permite aprovechar mejor el tiempo de cálculo.",
        "Podría ayudar a elegir cómo repartir el tiempo disponible entre problemas difíciles.",
    ),
    "token_time": Measure(
        "El tiempo por fragmento de texto",
        "¿Cuánto tardó en generar cada parte de la respuesta?",
        "Los modelos de lenguaje escriben en pequeños fragmentos. La espera se acumula en las respuestas largas.",
        "Podría ayudar a elegir un sistema para generar texto mientras alguien lo lee.",
    ),
    "missed": Measure(
        "La proporción de casos que pasaron inadvertidos",
        "¿Cuántos casos se le escaparon al sistema?",
        "La prueba cuenta los casos que el sistema debía detectar y pasó por alto. No cuenta las falsas alarmas.",
        "Podría orientar una revisión de los casos que el sistema no detecta.",
    ),
    "distance": Measure(
        "El error medio",
        "¿Cuánto se alejaron las estimaciones del valor real?",
        "Se mide cuánto se desvía cada estimación, tanto por encima como por debajo. Después se calcula el promedio.",
        "Podría ayudar a comparar métodos de estimación para la misma tarea.",
    ),
}


def names(mapping):
    return "(?P<term>" + "|".join(map(re.escape, sorted(mapping, key=len, reverse=True))) + ")"


RATE = names(RATES)
RESOURCE = names(RESOURCES)
VALUE = rf"(?P<value>{N})%"
REPORTED = r"\b(?:achiev(?:ed|es?|ing)|reach(?:ed|es|ing)?|obtain(?:ed|s|ing)?|report(?:ed|s|ing)?|attain(?:ed|s|ing)?|record(?:ed|s|ing)?|yield(?:ed|s|ing)?) (?:an? )?(?:average |mean |overall )?"
LEVELS = [
    re.compile(
        REPORTED
        + VALUE
        + " "
        + RATE
        + r"\b(?! (?:gains?|improvement|increase|boost|drop|loss|reduction)\b)"
    ),
    re.compile(REPORTED + RATE + " of " + VALUE + r"(?![\w/]|\s*(?:-|–|to)\s*\d)"),
]
SHIFT = re.compile(
    r"\b(?P<verb>raise[sd]?|improve[sd]?|increase[sd]?|reduce[sd]?|lower(?:ed|s)?|cut[s]?|raising|improving|increasing|reducing) (?:the )?(?:average |overall )?"
    + RATE
    + rf"(?: (?:on|for|with) [a-z0-9 -]{{1,45}})? from (?P<old>{N})% to "
    + VALUE
    + r"(?![\w/])"
)
CUT = re.compile(
    r"\b(?:reduces?|reduced|reducing|cuts?|lowered|lowers) (?:the )?(?:average |total )?"
    + RESOURCE
    + rf" by (?P<bound>up to )?(?:(?P<low>{N})%?\s*[-–]\s*)?"
    + VALUE
    + r"(?![\w/]|\s*(?:-|–|to|and|or)\s*\d)"
)
LOWER = re.compile(
    r"\b(?P<bound>up to )?"
    + VALUE
    + r" (?:lower|less|shorter) "
    + RESOURCE
    + r" (?:than|compared (?:to|with))\b"
)
SAVING = re.compile(
    r"\b(?:achiev(?:ed|es|ing)|deliver(?:s|ed)|obtain(?:s|ed)|report(?:s|ed)|yield(?:s|ed)|show(?:s|ed)) (?:an? )?"
    r"(?P<bound>up to )?"
    + VALUE
    + r" (?:reduction|decrease|saving) in "
    + RESOURCE
    + r" (?:over|relative to|against|compared (?:with|to))\b"
)
GAIN = re.compile(
    r"\b(?P<bound>up to )?"
    + VALUE
    + r" (?P<term>mae|mean absolute error) (?:improvement|reduction) (?:over|against|relative to)\b"
)
CAUTION = re.compile(
    r"\b(?:but|however|except|unless|although|despite|yet|only|hypothetically|target|project|propose to|predicts? that|upwards of|roughly|approximately|almost|nearly|at least|more than|less than|overestimat\w*|overstat\w*|underestimat\w*|as much as|as little as|contrary|in contrast|nonetheless|didn't|doesn't|wasn't|isn't|hasn't|cannot|notable decline|declined|worsened)\b"
)
NEXT = re.compile(
    r"^(?:but|however|nevertheless|except|in contrast|yet|without|despite|although|this (?:gain|advantage|improvement) (?:vanishes|disappears|does not))\b",
    re.I,
)


def number(value):
    return value.replace(".", tr(",", ".")) + "%"


# Compare durations only when both sides have the same unit and denominator.
TIMES = {
    "ms": "milisegundos",
    "s": "segundos",
    "seconds": "segundos",
    "minutes": "minutos",
    "hours": "horas",
}
PER = {
    "request": "solicitud",
    "patient": "paciente",
    "sample": "muestra",
    "image": "imagen",
    "task": "tarea",
    "query": "consulta",
    "document": "documento",
    "report": "informe",
}
DURATION = re.compile(
    rf"\b(?:faster|less time) \(({N}) (ms|s|seconds|minutes|hours) vs\.? ({N}) \2 per (\w+)\)"
)
# Shared verb over two conjuncts. The first measure is never used as the second.
COORDINATED = re.compile(
    rf"\b(reduc(?:ed|es|ing)|cuts?) (?:expected )?[a-z -]{{1,40}} by (?:up to )?{N}% and (?=(?:{'|'.join(RESOURCES)}) by )"
)
SUBJECTS = {
    **TASKS,
    r"game coach|gameplay": "Videojuegos",
    r"(?:icon|graphic|visual asset) generation": "Creación de gráficos",
    r"histopathology": "Análisis de muestras de tejido",
    r"healthcare|medical records": "Servicios de salud",
    r"cache management|caching": "Gestión de datos en memoria",
    r"investigative analysis|document analysis": "Análisis de documentos",
    r"forecast(?:s|ers|ing)?|time series": "Pronósticos",
    r"question answering": "Respuestas a preguntas",
    r"software (?:engineering|development)": "Desarrollo de software",
    r"web (?:agents?|navigation)": "Navegación web",
    r"mathematical reasoning|math problems?": "Problemas de matemática",
    r"reasoning": "Razonamiento",
    r"speech synthesis|text.to.speech": "Síntesis de voz",
    r"video generation": "Generación de video",
    r"data analysis": "Análisis de datos",
    r"planning": "Planificación",
    r"ai workloads?": "Cálculos de IA",
}


def headline(title, f, m):
    # Restrict topics to the two excerpts the reader can actually verify.
    for fragment in (title, f.quote):
        for pattern, topic in SUBJECTS.items():
            if re.search(r"\b(?:" + pattern + r")\b", fragment, re.I):
                label = f"{translated(topic)} · {m.question}"
                return label if len(label) <= 72 else m.question
    return m.question


# A qualifier between two rates belongs to its own arm of the comparison.
# Do not infer an initial/final pair from the mere presence of two percentages.
_ACTIONS = {
    "navigation": "llegar al destino",
    "search": "encontrar lo que se buscaba",
    "grasp": "agarrar el objeto",
    "grasping": "agarrar el objeto",
    "execution": "ejecutar la tarea",
    "task": "completar la tarea",
}
_METRIC = (
    r"(?P<metric>accuracy|error rate|success rate|(?:"
    + "|".join(_ACTIONS)
    + r") success(?: rate)?)"
)
_ARM = r"(?:for|with|using|under|after|before) [\w+./-]+(?: [\w+./-]+){0,6}?"
_LINKED = re.compile(
    rf"\b{_METRIC} (?:(?P<verb>improves?|improved|increased?|rose|dropped|decreased?|fell|went) )?"
    rf"from (?P<a>{N})% (?P<arm>{_ARM}) to (?P<b>{N})%(?![\w/])"
)
_PARALLEL = re.compile(
    rf"\b(?:achieves?|achieved|reaches?|reached|reports?|reported) (?P<a>{N})% {_METRIC},? "
    rf"(?:compared (?:with|to)|versus|against) (?P<b>{N})% (?P<arm>{_ARM})(?= and |[.,;]|$)(?: and (?P<c>{N})% for )?"
)
_MIXED = re.compile(
    r"\b(?:different|distinct|separate|another task|other task|other data|other group|precision|recall|f1|auc|auroc|macro|micro.averaged|relative gain|relative change|percentage points?|points?|up to|at most|would|expects?|aims?|intends?|projections?|respectively|false positive|false negative|attack|adversarial|unsafe|jailbreak)\b"
)


def linked_rates(s, quote):
    if _MIXED.search(s) or re.search(
        r"\b(?:unrelated|prior work|earlier work|unseen group|different populations|subgroups?|estimated|hypothesi[sz]ed)\b",
        s,
    ):
        return
    pair = _LINKED.search(s)
    match = pair or _PARALLEL.search(s)
    if not match:
        return
    metric = match["metric"]
    third = match.groupdict().get("c")
    if pair:
        extra = re.match(
            rf"(?: (?:for|after|with|using) [\w+./ -]{{1,55}})?, (?:versus |compared (?:with|to) |above (?:the )?(?:best )?baseline \()({N})%(?:\)| for )",
            s[pair.end() :],
        )
        if extra:
            third = extra[1]
    if s.count("%") != (3 if third else 2):
        return
    if re.search(r"\b(?:to|and|or|accuracy|rate|success|on)\b", match["arm"]):
        return
    values = [match["a"], match["b"]] + ([third] if third else [])
    if any(float(v) > 100 for v in values):
        return
    a, b = map(float, values[:2])
    if pair:
        verb = pair["verb"] or s[: pair.start()].strip().split(" ")[-1]
        if verb not in (
            "went",
            "increasing",
            "improving",
            "raising",
            "reducing",
            "lowering",
            "raises",
            "raised",
            "reduces",
            "reduced",
            "improves",
            "improved",
            "increased",
            "increases",
            "rose",
            "fell",
            "decreased",
            "decreases",
            "dropped",
            "lowered",
        ):
            return
        if a == b or (
            verb != "went"
            and (verb.startswith(("reduc", "lower", "decreas", "fell", "drop")) != (a > b))
        ):
            return
    key = metric if metric in MEASURES else "success rate"
    action = _ACTIONS.get(metric.split()[0])
    name = measurement(key, MEASURES[key]).name
    if action:
        action = translated(action)
        name = (
            tr("El porcentaje de intentos en que se logró ", "The share of successful attempts to ")
            + action
        )
    if metric == "accuracy" and "question answering" in s:
        name = tr("El porcentaje de respuestas correctas", "The share of correct answers")
    left, right = map(number, values[:2])
    if pair:
        result = (
            f"{name} went from {left} to {right}."
            if english()
            else f"{name} pasó del {left} al {right}."
        )
        if re.fullmatch(
            r"(?:with|using) (?:one|a single) (?:option|candidate|alternative)", match["arm"]
        ) and re.match(
            r" (?:with|using) (?:the (?:full|entire) (?:pool|set)|all (?:options|candidates|alternatives))\b",
            s[match.end() :],
        ):
            result = (
                (
                    f"With a single option, the system managed to {action} in {left} of attempts. With all options available, the rate reached {right}."
                    if english()
                    else f"Con una sola opción, se logró {action} en el {left} de los intentos. Al considerar todas las opciones, la cifra pasó al {right}."
                )
                if action
                else result
            )
        elif s[match.end() :].startswith(" after adaptation"):
            result = (
                f"After adaptation, {name.lower()} went from {left} to {right}."
                if english()
                else f"Tras adaptar el modelo, {name.lower()} pasó del {left} al {right}."
            )
        if third:
            result += (
                f" Another baseline scored {number(third)}."
                if english()
                else f" Otra referencia registró un {number(third)}."
            )
        fact = f"{left} → {right}"
    else:
        references = right + (tr(" y ", " and ") + number(third) if third else "")
        result = (
            (
                f"{name} was {left}. In comparison, "
                if english()
                else f"{name} fue del {left}. En la comparación, "
            )
            + (
                tr("las otras dos opciones registraron ", "the other two options scored ")
                if third
                else tr("la otra opción registró ", "the other option scored ")
            )
            + references
            + "."
        )
        fact = f"{left} vs. {references}" if english() else f"{left} frente a {references}"
    return Finding(key, quote, result, result, fact, form="pair" if pair else "comparison")


def relation(quote):
    s = quote.lower().replace("’", "'")
    s = notation(s)
    s = COORDINATED.sub(r"\1 ", s)
    s = s.replace("and at least as high as", "and as high as")
    if UNSURE.search(s) or CAUTION.search(s) or CONFLICT.search(s):
        return
    if re.search(
        r"\b(?:attack|jailbreak|adversarial|balanced accuracy|top[- ]?\d+|macro[- ]averaged|weighted accuracy|calibration error)\b",
        s,
    ):
        return
    if m := re.search(
        r"\b(?:model|method|system|algorithm) (?:wins|won) in (\d+) of (?:the )?(\d+) (?:experiments|trials|projects|benchmarks|datasets|tasks|tests)\b",
        s,
    ):
        a, b = m.groups()
        if len(a) <= 8 and len(b) <= 8 and 0 < int(a) <= int(b):
            return Finding(
                "wins",
                quote,
                (
                    f"The model won {a} of {b} comparisons."
                    if english()
                    else f"El modelo ganó en {a} de {b} comparaciones."
                ),
                (
                    f"The test covered {b} cases. The model won {a}."
                    if english()
                    else f"Se compararon los resultados en {b} casos. El modelo ganó en {a}."
                ),
                (f"{a} of {b}" if english() else f"{a} de {b}"),
                form="count",
            )
    if m := DURATION.search(s):
        a, unit, b, per = m.groups()
        if per in PER and 0 < float(a) < float(b):
            a, b = a.replace(".", tr(",", ".")), b.replace(".", tr(",", "."))
            return Finding(
                "runtime",
                quote,
                (
                    f"Time per {per} was {a} {unit}, compared with {b} {unit} for the alternative."
                    if english()
                    else f"El tiempo por {PER[per]} fue de {a} {TIMES[unit]}, frente a {b} {TIMES[unit]} con la otra opción."
                ),
                (
                    f"For each {per}, one option took {a} {unit} and the other took {b} {unit}."
                    if english()
                    else f"Por cada {PER[per]}, una opción tardó {a} {TIMES[unit]} y la otra, {b}."
                ),
                (f"{a} vs. {b} {unit}" if english() else f"{a} frente a {b} {unit}"),
                form="duration",
            )
    speed_text = re.sub(r"\bup to an? (?=\d)", "up to ", s)
    speed = re.search(
        rf"\b(?:achieve[sd]?|deliver(?:s|ed)?|obtain(?:s|ed)?|yield(?:s|ed)?|report(?:s|ed)?) (?:an? )?(?P<bound>up to )?(?P<factor>{N})\s*[×x] (?:(?:inference|training|execution|overall|end-to-end) )?speedup (?:over|against|relative to|compared (?:with|to))\b",
        speed_text,
    )
    if not speed:
        speed = re.search(
            rf"\b(?:runs?|ran|executes?|executed|operates?|operated|processes|processed|is|was) (?P<bound>up to )?(?P<factor>{N})\s*[×x] faster than\b",
            s,
        )
    if (
        speed
        and len(re.findall(r"\d\s*[×x](?![a-z])", s)) == 1
        and ("up to" not in s or speed["bound"])
        and 1 < float(speed["factor"]) < 10000
        and not re.search(
            r"\b(?:expect|estimate|theoretical|predicted|ideal|projected|maximum)\b", s
        )
    ):
        bound = bool(speed["bound"])
        factor = (tr("hasta ", "up to ") if bound else "") + speed["factor"].replace(
            ".", tr(",", ".")
        )
        summary = (
            f"In this test the system ran at {factor} times the speed of the baseline."
            if english()
            else f"En la prueba, la velocidad fue {factor} veces la del método de referencia."
        )
        return Finding(
            "runtime", quote, summary, summary, factor + tr(" veces", " times"), bound, "speedup"
        )
    if linked := linked_rates(s, quote):
        return linked
    m = SHIFT.search(s)
    if m and "up to" not in s:
        old, new = map(float, (m["old"], m["value"]))
        down = m["verb"].startswith(("reduc", "lower", "cut"))
        if max(old, new) > 100 or old == new or down != (old > new):
            return
        key = RATES[m["term"]]
        a, b = number(m["old"]), number(m["value"])
        name = measurement(key, MORE.get(key) or MEASURES[key]).name
        return Finding(
            key,
            quote,
            (f"{name} went from {a} to {b}." if english() else f"{name} pasó del {a} al {b}."),
            (
                f"{name} was {a}. In the new test it was {b}."
                if english()
                else f"{name} era del {a}. En la nueva prueba fue del {b}."
            ),
            f"{a} → {b}",
            form="pair",
        )
    for pattern in LEVELS:
        m = pattern.search(s)
        if not m or "up to" in s or float(m["value"]) > 100:
            continue
        if re.match(r",? (?:versus|vs\.?|compared (?:to|with)|against|instead of)\s", s[m.end() :]):
            continue
        if re.search(
            rf"\b(?:and|or|versus|vs\.?|to) {N}% (?:on|at|for|with|in|under|when|across|after|before)\b",
            s[m.end() :],
        ):
            return
        key = RATES[m["term"]]
        value = number(m["value"])
        name = measurement(key, MORE.get(key) or MEASURES[key]).name
        return Finding(
            key,
            quote,
            (
                f"{name} was {value} in this evaluation."
                if english()
                else f"{name} fue del {value} en la evaluación."
            ),
            (
                f"In the test, {name.lower()} was {value}."
                if english()
                else f"En la prueba, {name.lower()} fue del {value}."
            ),
            value,
            form="level",
        )
    for pattern in (CUT, LOWER, GAIN, SAVING):
        m = pattern.search(s)
        if not m:
            continue
        key = RESOURCES[m["term"]]
        second = re.match(
            r" (?:compared (?:with|to)|relative to|against) [\w .+/-]{1,65}? and ("
            + N
            + r")% (?:compared (?:with|to)|relative to|against) ",
            s[m.end() :],
        )
        if second:
            if (
                s.count("%") != 2
                or not 0 < float(second[1]) <= 100
                or not 0 < float(m["value"]) <= 100
                or m.groupdict().get("low")
            ):
                return
            one = (tr("hasta ", "up to ") if m["bound"] else "") + number(m["value"])
            two = number(second[1])
            name = measurement(key, MORE.get(key) or MEASURES[key]).name
            result = (
                f"{name} fell by {one} against one baseline and by {two} against another."
                if english()
                else f"{name} bajó {one} frente a una referencia y {two} frente a otra."
            )
            return Finding(
                key,
                quote,
                result,
                result,
                (f"{one} and {two}" if english() else f"{one} y {two}"),
                bool(m["bound"]),
                "comparisons",
            )
        if (
            m["term"]
            in {
                "peak memory consumption",
                "peak memory usage",
                "response latency",
                "inference latency",
            }
            and s.count("%") > 1
            and not m.groupdict().get("low")
        ):
            return
        name = measurement(key, MORE.get(key) or MEASURES[key]).name
        low = m.groupdict().get("low")
        maximum = bool(m["bound"])
        if not 0 < float(m["value"]) <= 100 or ("up to" in s and not maximum):
            return
        high = number(m["value"])
        if low:
            if maximum or not 0 < float(low) < float(m["value"]):
                return
            amount = (
                f"between {number(low)} and {high}"
                if english()
                else f"entre un {number(low)} y un {high}"
            )
            fact = f"{low}–{high} less" if english() else f"{low.replace('.', ',')}–{high} menos"
        else:
            amount = (tr("hasta un ", "up to ") if maximum else tr("un ", "")) + high
            fact = (tr("hasta ", "up to ") if maximum else "") + high + tr(" menos", " less")
        return Finding(
            key,
            quote,
            (f"{name} fell by {amount}." if english() else f"{name} se redujo {amount}."),
            (
                f"In the comparison, {name.lower()} fell by {amount}."
                if english()
                else f"En la comparación, {name.lower()} bajó {amount}."
            ),
            fact,
            maximum,
            "range" if low else "relative",
        )


def expand(d):
    sentences = re.split(r"(?<!vs\.)(?<=[.!?])\s+", d.primary.text)
    for i, quote in enumerate(sentences):
        if (
            not quote
            or (
                quote not in d.passage
                and not (
                    d.passage.endswith("vs.")
                    and len(d.passage) >= 24
                    and quote.startswith(d.passage)
                )
            )
            or (i + 1 < len(sentences) and NEXT.search(sentences[i + 1]))
        ):
            continue
        f = relation(quote)
        if not f:
            continue
        m = measurement(f.metric, MORE.get(f.metric) or MEASURES[f.metric])
        title = headline(d.primary.title, f, m)
        if f.form == "speedup":
            title = tr("¿Cuánto se aceleró el procesamiento?", "How much faster was processing?")
        if f.metric == "success rate" and re.search(r"\b(?:grasp|grasping) success", quote, re.I):
            title = tr(
                "¿Con qué frecuencia se logró agarrar el objeto?",
                "How often did the robot manage to pick up the object?",
            )
        if f.metric == "success rate" and re.search(r"\bsearch success", quote, re.I):
            title = tr(
                "¿Con qué frecuencia se encontró lo que se buscaba?",
                "How often did the system find what it was looking for?",
            )
        limit = []
        if re.search(r"\bon test videos\b", quote, re.I):
            limit.append(
                tr(
                    "La comparación se hizo con videos de prueba.",
                    "The comparison used test videos.",
                )
            )
        if f.form == "count":
            limit.append(
                tr(
                    "El recuento no indica por cuánto ganó en cada caso.",
                    "The count does not tell us the margin of each win.",
                )
            )
        if f.form == "speedup":
            limit.append(
                tr(
                    "La velocidad depende del equipo y de la tarea. La cifra no mide la calidad del resultado.",
                    "Speed depends on the device and task. It does not measure the quality of the result.",
                )
            )
        if f.maximum:
            limit.append(
                tr(
                    "Es el máximo informado. El promedio puede ser menor.",
                    "This is the highest value reported. The average may be lower.",
                )
                if f.form == "speedup"
                else tr(
                    "Es la mayor reducción que informaron los autores. El promedio puede ser menor.",
                    "This is the largest reduction reported. The average may be lower.",
                )
            )
        if f.form == "level":
            limit.append(
                tr(
                    "La cifra describe el resultado de la prueba. Por sí sola no indica cuánto mejoró el sistema.",
                    "This is a test score. On its own it does not tell us how much the system improved.",
                )
            )
        if f.form == "range":
            limit.append(
                tr("La reducción varió entre las pruebas.", "The reduction varied across tests.")
            )
        if re.search(r"\bsimulat(?:ed|ions?|or)\b", quote, re.I):
            limit.append(
                tr(
                    "El resultado corresponde a una simulación.",
                    "The result comes from a simulation.",
                )
            )
        if re.search(r"\b(?:automated judge|(?:vlm|llm|model) judge)\b", quote, re.I):
            limit.append(
                tr("Otro modelo evaluó las respuestas.", "Another model judged the answers.")
            )
        if re.search(r"\bretrospective\b", quote, re.I):
            limit.append(
                tr(
                    "El equipo revisó registros anteriores. Falta comprobar el resultado en casos nuevos.",
                    "The team reviewed past records. The result still needs checking on new cases.",
                )
            )
        if f.metric == "missed":
            limit.append(
                tr(
                    "Es una reducción relativa. No indica cuántos casos se detectaron en total.",
                    "This is a relative reduction. It does not tell us the total number of cases detected.",
                )
            )
        if not limit:
            limit.append(
                tr(
                    "El resultado corresponde a las condiciones de la prueba y puede cambiar con otros datos.",
                    "The result applies to this test and may change with different data.",
                )
            )
        return dict(
            title=title,
            short=title,
            fact=f.fact,
            summary=f.result,
            context=m.meaning,
            use=m.use,
            limit=" ".join(limit),
            evidence=[d.primary.title, quote],
            extractive=True,
            family=f.metric + "/" + f.form,
            simple=f.simple,
        )
