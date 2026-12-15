"""Evidence-bound comparisons. Keep the quantity, its scope and the interpretation separate."""

import re
from dataclasses import dataclass

from .english import measurement
from .i18n import english, label, tr


@dataclass(frozen=True)
class Measure:
    name: str
    question: str
    meaning: str
    use: str
    units: str = "%"


TIME = "ms seconds minutes hours days"
MEASURES = {
    "success rate": Measure(
        "La proporción de tareas completadas",
        "¿Cuántas tareas pudo completar el sistema?",
        "Una tarea solo cuenta si el sistema llega al resultado que exige la prueba.",
        "Podría ayudar a decidir qué tareas delegar y cuáles conviene supervisar.",
    ),
    "accuracy": Measure(
        "La proporción de aciertos",
        "¿Cuántas veces acertó el sistema?",
        "El total de aciertos puede ocultar errores frecuentes en los casos más raros.",
        "Podría orientar una revisión de los casos en los que el sistema todavía se equivoca.",
    ),
    "missed defects": Measure(
        "La proporción de defectos que pasaron inadvertidos",
        "¿Cuántos defectos pasaron inadvertidos?",
        "Un defecto que pasa inadvertido puede llegar al consumidor.",
        "Podría ayudar a decidir qué productos revisar a mano.",
    ),
    "error rate": Measure(
        "La proporción de errores",
        "¿Con qué frecuencia se equivocó el sistema?",
        "La frecuencia de los errores y la gravedad de sus consecuencias son dos cosas distintas.",
        "Podría ayudar a estimar cuántos resultados habría que corregir.",
    ),
    "error": Measure(
        "El error",
        "¿Cómo cambió el error?",
        "Un error menor acerca el resultado a la referencia. El porcentaje de reducción no indica cuántas veces acertó el sistema.",
        "Podría ayudar a decidir qué método conviene probar con datos nuevos.",
        "",
    ),
    "prediction error": Measure(
        "El error de las predicciones",
        "¿Cuánto se alejaron las predicciones de la realidad?",
        "El error mide la distancia entre lo previsto y lo que ocurrió. Una distancia menor indica una predicción más cercana.",
        "Podría ayudar a elegir entre dos métodos de pronóstico para la misma tarea.",
        "",
    ),
    "training time": Measure(
        "El tiempo de entrenamiento",
        "¿Cuánto tardó en aprender el modelo?",
        "Cada vez que se entrena el modelo desde cero hay que reservar ese tiempo.",
        "Podría servir para planificar cuándo actualizar un modelo.",
        TIME,
    ),
    "latency": Measure(
        "El tiempo de respuesta",
        "¿Cuánto hubo que esperar por una respuesta?",
        "La demora se acumula cuando cada paso necesita la respuesta del anterior.",
        "Podría ayudar a evaluar si el sistema responde a tiempo para una conversación.",
        TIME,
    ),
    "runtime": Measure(
        "El tiempo de ejecución",
        "¿Cuánto tardó el sistema en terminar?",
        "El tiempo por tarea condiciona cuánto trabajo se puede terminar en un día.",
        "Podría ayudar a calcular cuánto tardaría un lote de tareas similares.",
        TIME,
    ),
    "memory": Measure(
        "El uso de memoria",
        "¿Cuánta memoria necesitó el sistema?",
        "Si el programa supera la memoria disponible, el equipo puede volverse lento o detener la tarea.",
        "Podría orientar la elección del equipo donde ejecutar el programa.",
        "gb mb",
    ),
    "peak memory": Measure(
        "El pico de memoria",
        "¿Cuánta memoria necesitó en el momento de mayor consumo?",
        "Un pico breve puede superar la capacidad del equipo aunque el consumo habitual sea bajo.",
        "Podría ayudar a elegir un equipo con memoria suficiente.",
        "gb mb",
    ),
    "energy consumption": Measure(
        "El consumo de energía",
        "¿Cuánta energía consumió el sistema?",
        "Al repetir el mismo cálculo muchas veces, una pequeña diferencia de consumo se acumula.",
        "Podría ayudar a estimar cuánto trabajo permite una carga de batería.",
        "joules kwh",
    ),
    "cost": Measure(
        "El costo",
        "¿Cuánto costó realizar la tarea?",
        "Cuando una tarea se repite, cada diferencia en el costo se multiplica por el número de ejecuciones.",
        "Podría ayudar a calcular el presupuesto para repetir esa tarea.",
        "dollars",
    ),
    "throughput": Measure(
        "El volumen de trabajo por unidad de tiempo",
        "¿Cuánto trabajo pudo hacer en el mismo tiempo?",
        "Si llegan más pedidos de los que el sistema puede procesar, se forma una cola.",
        "Podría ayudar a calcular cuántos equipos hacen falta para procesar una tanda de pedidos.",
        "",
    ),
}
N = r"(?:\d+(?:\.\d+)?)"
TERM = r"\b(" + "|".join(sorted(MEASURES, key=len, reverse=True)) + r")\b"
PAIR = re.compile(
    TERM
    + rf"\s+(?:(increased|increases|rose|rises|improved|improves|fell|falls|decreases|decreased|dropped|drops|went|grew)\s+)?from ({N})\s*(%|[a-z]+)?\s*to ({N})\s*(%|[a-z]+)(?![\w/])"
)
CHANGE = re.compile(
    r"\b(reduc(?:e[sd]?|ing)|cut[s]?|lower(?:ed|s)?|increas(?:e[sd]?|ing)|improve[sd]?|scales?) (?:the )?(?:(?:processing|evaluation|overall|average|total|verified|image|request|data|system) ){0,2}"
    + TERM
    + rf" by (up to )?({N})(%|x|×)(?![\w/])"
)
DIRECT = re.compile(
    TERM
    + rf"(?: of| was| is| reached| at)? ({N})%,? (?:versus|vs\.?|compared (?:with|to)|against) ({N})%(?![\w/])"
)
RATES = {"missed defects", "accuracy", "error rate", "success rate"}
UNSURE = re.compile(
    r"\b(?:aims? to|plan to|hope to|intend to|if|predicted to|simply assuming|assume|hypothesi[sz]e|estimated|cannot|unlikely|without|would|might|could|may|never|no|not|failed|potential|expected|projected|hypothetical|at most|didn't|doesn't|can)\b",
    re.I,
)


@dataclass(frozen=True)
class Finding:
    metric: str
    quote: str
    result: str
    simple: str
    fact: str
    maximum: bool = False
    form: str = "comparison"


POINTS = re.compile(
    rf"\b(increased?|improve[sd]?|raised?|reduced?|lowered?) (?:the )?(accuracy|success rate|error rate) by ({N}) percentage points?\b"
)
RANGE = re.compile(rf"\bmean error (?:was|is) ({N})% (?:to|and) ({N})% lower than\b")
SUCCESS = re.compile(r"\bsuccess(?: rate)?(?: on [a-z -]{1,36}?)? from (?=\d)")
CONFLICT = re.compile(r"\b(?:attack|adversarial|unsafe|failure|jailbreak) (?:task )?success\b")


def notation(sentence):
    """Normalize typesetting for matching only. Keep the verbatim source as evidence."""
    sentence = sentence.replace(r"\%", "%").replace(r"\times", "×")
    sentence = re.sub(r"\$([0-9.]+(?:%|×))\$|\$(×)\$", lambda m: m[1] or m[2], sentence)
    sentence = re.sub(r"(?<=\d)--(?=\d)", "–", sentence)
    return re.sub(r"(?<=\d)\s+%", "%", sentence)


def extract(sentence, units):
    s = notation(sentence.lower())
    if (
        CONFLICT.search(s)
        or UNSURE.search(s)
        or re.search(
            r"\b(?:f[- ]?1|auroc|auc|balanced accuracy|top[- ]?\d+ accuracy|relative error rate)\b",
            s,
        )
    ):
        return
    s = SUCCESS.sub("success rate from ", s)
    if "up to" not in s and (m := POINTS.search(s)):
        verb, metric, value = m.groups()
        if not 0 < float(value) <= 100:
            return
        down = verb.startswith(("reduc", "lower"))
        if metric == "error rate" and verb.startswith("improv"):
            return
        verb = tr("bajó", "fell by") if down else tr("subió", "rose by")
        points = value.replace(".", tr(",", ".")) + tr(" puntos porcentuales", " percentage points")
        name = measurement(metric, MEASURES[metric]).name
        return Finding(
            metric,
            sentence,
            f"{name} {verb} {points}.",
            (
                f"Compared with the baseline, {name.lower()} {verb} {points}."
                if english()
                else f"Al comparar los dos porcentajes, {name.lower()} {verb} {points}."
            ),
            points,
            form="points",
        )
    if "up to" not in s and (m := RANGE.search(s)):
        a, b = m.groups()
        if not 0 < float(a) <= float(b) <= 100:
            return
        a, b = a.replace(".", tr(",", ".")), b.replace(".", tr(",", "."))
        return Finding(
            "error",
            sentence,
            (
                f"Average error was {a}% to {b}% lower than the baseline."
                if english()
                else f"El error medio fue entre un {a}% y un {b}% menor que el de la referencia."
            ),
            (
                f"Average error fell by {a}% to {b}%."
                if english()
                else f"El error medio bajó entre un {a}% y un {b}%."
            ),
            (f"{a}–{b}% less" if english() else f"{a}–{b}% menos"),
        )
    if m := DIRECT.search(s):
        metric, a, b = m.groups()
        if metric not in RATES or "up to" in s or max(float(a), float(b)) > 100:
            return
        a, b = a.replace(".", tr(",", ".")), b.replace(".", tr(",", "."))
        name = measurement(metric, MEASURES[metric]).name
        return Finding(
            metric,
            sentence,
            (
                f"{name} was {a}%, compared with {b}% for the baseline."
                if english()
                else f"{name} fue del {a}%, frente al {b}% de la referencia."
            ),
            (
                f"{name} was {a}%. The baseline was {b}%."
                if english()
                else f"{name} fue del {a}%. La referencia registró un {b}%."
            ),
            (f"{a}% vs. {b}%" if english() else f"{a}% frente a {b}%"),
        )
    if m := PAIR.search(s):
        if len(re.findall(r"\bfrom \d", s)) > 1 or re.search(
            r"\b(?:in|for|on) (?:one|a single) (?:pair|case|subset|subgroup|example|run|trial)\b", s
        ):
            return
        metric, verb, a, u, b, v = m.groups()
        if "up to" in s or (u and u != v) or v not in MEASURES[metric].units.split():
            return
        if verb in ("increases", "rises", "improves", "falls", "decreases", "drops") and re.search(
            r"\b(?:unless|but|except|however|expected|potential|could|might|failed)\b", s
        ):
            return
        if metric in RATES and max(float(a), float(b)) > 100:
            return
        if (
            verb
            and verb != "went"
            and (
                (verb in ("fell", "falls", "decreases", "decreased", "drops", "dropped"))
                != (float(a) > float(b))
                or float(a) == float(b)
            )
        ):
            return
        suffix = "%" if v == "%" else " " + units[v]
        a, b = a.replace(".", tr(",", ".")), b.replace(".", tr(",", "."))
        left = a + ("%" if v == "%" else "")
        right = b + suffix
        name = measurement(metric, MEASURES[metric]).name
        return Finding(
            metric,
            sentence,
            (
                (
                    f"The system completed {right} of tasks, compared with {left} for the baseline."
                    if english()
                    else f"El sistema completó el {right} de las tareas, frente al {left} de la referencia."
                )
                if metric == "success rate"
                else (
                    f"{name} went from {left} to {right}."
                    if english()
                    else f"{name} pasó de {left} a {right}."
                )
            ),
            (
                f"{name} was {a + suffix}. In the comparison it reached {right}."
                if english()
                else f"{name} era de {a + suffix}. En la comparación pasó a {right}."
            ),
            f"{left} → {right}",
            form="pair",
        )
    if m := CHANGE.search(s):
        verb, metric, maximum, value, unit = m.groups()
        if re.match(r"\s*(?:-|–|to|and|or)\s*\d", s[m.end() :]):
            return
        down = verb.startswith(("reduc", "cut", "lower"))
        amount = value.replace(".", tr(",", "."))
        if float(value) <= 0 or ("up to" in s and not maximum):
            return
        if unit != "%":
            if metric != "throughput" or down or float(value) <= 1:
                return
            factor = (tr("hasta ", "up to ") if maximum else "") + amount + tr(" veces", " times")
            return Finding(
                metric,
                sentence,
                (
                    (
                        f"In the time it took to run one evaluation, the system ran {factor.removesuffix(' times')}."
                        if english()
                        else f"En el tiempo que antes llevaba hacer una evaluación, el sistema pudo hacer {'hasta ' if maximum else ''}{amount}."
                    )
                    if "evaluation throughput" in s
                    else (
                        f"In the same time, the system processed {factor} the baseline workload."
                        if english()
                        else f"En el mismo tiempo, el sistema procesó {factor} el volumen de trabajo de referencia."
                    )
                ),
                (
                    f"The system handled {factor} as much work in the same time."
                    if english()
                    else f"El volumen de trabajo se multiplicó por {factor.removesuffix(' veces')} en el mismo tiempo."
                ),
                factor,
                bool(maximum),
                form="factor",
            )
        if (
            down
            and float(value) > 100
            or verb.startswith("improv")
            and metric not in ("accuracy", "success rate", "throughput")
        ):
            return
        sign = tr("bajó", "fell by") if down else tr("subió", "rose by")
        amount = (tr("hasta un ", "up to ") if maximum else tr("un ", "")) + amount + "%"
        return Finding(
            metric,
            sentence,
            f"{measurement(metric, MEASURES[metric]).name} {sign} {amount}.",
            (
                f"In the test, {measurement(metric, MEASURES[metric]).name.lower()} {sign} {amount} compared with the baseline."
                if english()
                else f"En la prueba, {measurement(metric, MEASURES[metric]).name.lower()} {sign} {amount} frente a la referencia."
            ),
            amount + (tr(" menos", " less") if down else tr(" más", " more")),
            bool(maximum),
            form="relative",
        )


# Topic and quantity are independent: any task can be paired with any measure.
TASKS = {
    r"heart rate (?:estimat\w*|monitor\w*)": "Medición del pulso",
    r"robot(?:s|ic)?|robot navigation": "Robótica",
    r"speech recognition|automatic transcription": "Reconocimiento de voz",
    r"image classification|image recognition": "Reconocimiento de imágenes",
    r"cloud[- ]management|cloud operations": "Gestión de servicios en la nube",
    r"code generation|program synthesis": "Escritura de programas",
    r"code repair|bug fixing": "Corrección de programas",
    r"machine translation": "Traducción automática",
    r"object detection": "Detección de objetos",
    r"weather forecast\w*": "Pronóstico del tiempo",
    r"robotic manipulation|robot grasping": "Manipulación de objetos con robots",
    r"autonomous driving": "Conducción autónoma",
    r"visual question answering": "Preguntas sobre imágenes",
    r"information retrieval|document retrieval": "Búsqueda de documentos",
    r"image generation": "Generación de imágenes",
    r"medical imaging": "Análisis de imágenes médicas",
    r"material discovery|materials discovery": "Búsqueda de materiales",
    r"language model serving|llm serving": "Servicios de IA",
}


def heading(d, found, measure):
    from .preferences import topics

    text = found.quote + " " + d.primary.title
    topic = next(
        (
            name
            for pattern, name in TASKS.items()
            if re.search(r"\b(?:" + pattern + r")\b", text, re.I)
        ),
        None,
    )
    if not topic:
        topic = next(iter(topics(d.primary)), None)
    if topic:
        topic = label(topic)
        title = topic + " · " + measure.question
        if len(title) <= 72:
            return title
        return topic + " · " + measure.name.lower()
    return measure.question


def compose(d, units):
    for sentence in re.split(r"(?<=[.!?])\s+", d.primary.text):
        if not sentence or sentence not in d.passage:
            continue
        found = extract(sentence, units)
        if not found:
            continue
        measure = measurement(found.metric, MEASURES[found.metric])
        scope = tr(
            "La comparación solo cubre las condiciones de esta prueba.",
            "The comparison covers only the conditions tested.",
        )
        if re.search(r"\bsimulat(?:ed|ion|ions|or)\b", sentence, re.I):
            scope = tr(
                "El resultado se obtuvo en una simulación. Falta comprobarlo fuera de ella.",
                "The test ran in a simulation. The result still needs to be checked in the real world.",
            )
        elif re.search(r"\binternal\b", sentence, re.I):
            scope = tr(
                "El equipo usó pruebas internas. El resultado podría cambiar en otras organizaciones.",
                "The test was internal. Other organizations may see different results.",
            )
        if found.maximum:
            scope = (
                tr(
                    "Es el máximo que informaron los autores. No indica el promedio. ",
                    "This is the highest reported value, not the average. ",
                )
                + scope
            )
        title = heading(d, found, measure)
        context = measure.meaning
        use = measure.use
        result = found.result
        if found.metric == "success rate" and found.form == "pair":
            context = tr(
                "Una tarea puede exigir varios pasos. Que el sistema acierte en uno de ellos no garantiza que termine el trabajo.",
                "A task may take several steps. Getting one step right does not guarantee that the system will finish the job.",
            )
            if re.search(r"\bcloud[- ]management\b", sentence, re.I):
                title = (
                    tr("Una IA completó más tareas en la nube", "AI completed more cloud tasks")
                    if re.search(r"\bimproves (?:full[- ])?success rate from", sentence, re.I)
                    else tr(
                        "¿Cuántas tareas en la nube completó el sistema?",
                        "How many cloud tasks did the system complete?",
                    )
                )
                context = tr(
                    "Para gestionar servicios en la nube, una IA puede tener que elegir entre muchas operaciones. Elegir bien una sola vez no alcanza si falla un paso posterior.",
                    "Managing cloud services can require a series of decisions. One correct choice is not enough if a later step fails.",
                )
                use = tr(
                    "Podría ayudar a decidir qué tareas de administración conviene automatizar y cuáles requieren supervisión.",
                    "This could help choose which administrative tasks to automate and which to supervise.",
                )
            elif re.search(r"\brobot\b", sentence, re.I):
                title = tr(
                    "¿Con qué frecuencia logró el robot completar la tarea?",
                    "How often did the robot finish the task?",
                )
        if found.form == "relative" and found.metric in RATES:
            context = tr(
                "El porcentaje mide el cambio respecto de la proporción inicial. Para saber cuántos casos representa hace falta conocer el punto de partida.",
                "This percentage is relative to the starting rate. You need that rate to work out how many cases it represents.",
            )
        if found.form == "points":
            context = tr(
                "Los puntos porcentuales indican la diferencia entre dos porcentajes. Por sí solos no dicen cuál fue el resultado final.",
                "Percentage points measure the gap between two percentages. They do not tell you the final rate on their own.",
            )
        if (
            found.metric == "throughput"
            and "evaluation throughput" in sentence.lower()
            and found.form == "factor"
        ):
            title = tr(
                "Cómo comparar más versiones de un programa en el mismo tiempo",
                "Comparing more program versions in the same time",
            )
            context = tr(
                "Para elegir entre muchas versiones de un programa hay que probarlas. Si las pruebas tardan demasiado, se pueden comparar menos alternativas.",
                "Teams have to test different versions before choosing one. Slow tests limit how many they can compare.",
            )
            use = tr(
                "Podría permitir que un equipo compare más alternativas antes de elegir una.",
                "This could let a team compare more alternatives before choosing one.",
            )
            scope = scope.replace(
                tr(
                    "La comparación solo cubre las condiciones de esta prueba.",
                    "The comparison covers only the conditions tested.",
                ),
                "",
            ).strip() + tr(
                " La cifra mide cuántas pruebas se hicieron, no cuánto mejoró el programa.",
                " The figure counts tests run. It does not measure improvements to the program.",
            )
        return dict(
            title=title,
            short=title,
            fact=found.fact,
            summary=result,
            context=context,
            use=use,
            limit=scope,
            evidence=[d.primary.title, found.quote],
            extractive=True,
            family=found.metric + "/" + found.form,
            simple=found.simple,
        )
