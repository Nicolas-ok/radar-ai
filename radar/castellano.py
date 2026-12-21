"""Extractive Spanish briefs. No external inference and no ranking decisions."""

import re

from .core import fold
from .i18n import english, label, tr, using
from .inference import spanish

# Subject headings are descriptions of the research area, not translated claims.
_SUBJECTS = [
    (r"\b(?:wind power|wind energy)", "Pronóstico de energía eólica"),
    (r"\b(?:rainfall|flood|precipitation|weather forecast)", "Pronósticos meteorológicos"),
    (r"\b(?:clinical records|medical records|healthcare data)", "Privacidad de datos clínicos"),
    (r"\b(?:autonomous driving|driving polic)", "Conducción autónoma"),
    (r"\bsteels?\b", "Diseño de aceros con IA"),
    (r"\balloys?\b", "Diseño de aleaciones con IA"),
    (r"\b(?:crystal|materials?|composite)\b", "Diseño de materiales con IA"),
    (r"\b(?:geolog|sedimentolog|stratigraph)", "Análisis de evidencia geológica"),
    (r"\b(?:collusion|cartel)", "Coordinación entre agentes de IA"),
    (r"\b(?:data agents?|data analysis)", "Agentes de IA para analizar datos"),
    (r"\b(?:speech recognition|transcri)", "Reconocimiento de voz"),
    (r"\b(?:drug|protein|molecul)", "Investigación molecular"),
    (r"\b(?:clinical|patient|hospital)", "Investigación clínica con IA"),
    (r"\b(?:robot|grasp)", "Robótica"),
    (r"\b(?:climate|drought)", "Modelos de clima"),
    (r"\b(?:vision|image|video)", "Análisis de imágenes"),
    (r"\b(?:theorem|conjecture|lower bound)", "Límites matemáticos de la IA"),
    (r"\b(?:reasoning|planning)", "Razonamiento y planificación"),
    (r"\b(?:agent|autonomous)", "Agentes de IA"),
    (r"\b(?:inference|memory|compression)", "Eficiencia de los modelos"),
    (r"\b(?:language model|llm)", "Modelos de lenguaje"),
]
_METRICS = {
    "energy consumption": "El consumo de energía",
    "energy use": "El uso de energía",
    "power consumption": "El consumo eléctrico",
    "peak memory": "El pico de memoria",
    "memory usage": "El uso de memoria",
    "memory": "La memoria",
    "latency": "La latencia",
    "accuracy": "La exactitud",
    "error rate": "La tasa de error",
    "error": "El error",
    "score": "El puntaje",
    "success": "La tasa de éxito",
    "success rate": "La tasa de éxito",
    "tool calls": "Las llamadas a herramientas",
    "cost": "El costo",
    "costs": "Los costos",
    "training time": "El tiempo de entrenamiento",
    "runtime": "El tiempo de ejecución",
    "failures": "Las fallas",
    "falls": "Las caídas",
    "inference time": "El tiempo de inferencia",
    "raw-material cost": "El costo de la materia prima",
    "precision": "La precisión",
}
_UNITS = {
    "joules": "julios",
    "hours": "horas",
    "minutes": "minutos",
    "seconds": "segundos",
    "days": "días",
    "points": "puntos",
    "dollars": "dólares",
    "watts": "vatios",
    "gb": "GB",
    "mb": "MB",
    "ms": "ms",
    "kwh": "kWh",
    "%": "%",
}
_NUM = r"\d+(?:\.\d+)?"
_PAIR = re.compile(
    r"\b("
    + "|".join(_METRICS)
    + r")\b[^.,;:0-9]{0,27}?\bfrom ("
    + _NUM
    + r")\s*(%|[a-z]+)?\s+to ("
    + _NUM
    + r")\s*(%|[a-z]+)?(?![\w.]*\d)",
    re.I,
)
_REDUCTION = re.compile(
    r"\b(?:cut[s]?|reduc(?:ed|es?)|lower(?:ed|s)?) (?:the )?("
    + "|".join(_METRICS)
    + r") by ("
    + _NUM
    + r")%(?: and (\w+) by ("
    + _NUM
    + r")%)?",
    re.I,
)
_UNSAFE = re.compile(
    r"\b(?:aims? to|plans? to|intends? to|cannot|not|never|might|could|may|would|potential|expected|up to|at most|projected|hypothetical|no|failed to)\b",
    re.I,
)


_RANGE = rf"{_NUM}(?:\s*[-–]\s*{_NUM})?"
_TRADE = re.compile(
    rf"\bretain(?:ing|ed|s)? ({_RANGE})% of [^,;.]*?\b(strength|performance|accuracy|capacity|efficiency)\b.{{0,30}}?\b({_RANGE})% lower (raw.material cost|cost|energy consumption|latency)",
    re.I,
)
_GROUP = re.compile(
    r"\b(\d+) (?:of|out of) (\d+) (models|agents|robots|participants|patients|systems) (formed a cartel|completed the task|solved the problem|reached the goal|failed the test|colluded|recovered)\b",
    re.I,
)
_ACTIONS = {
    "formed a cartel": "formaron un cartel",
    "completed the task": "completaron la tarea",
    "solved the problem": "resolvieron el problema",
    "reached the goal": "alcanzaron la meta",
    "failed the test": "fallaron la prueba",
    "colluded": "se coordinaron en secreto",
    "recovered": "se recuperaron",
}
_GROUPS = {
    "models": "modelos",
    "agents": "agentes",
    "robots": "robots",
    "patients": "pacientes",
    "participants": "participantes",
    "systems": "sistemas",
}


def units():
    if english():
        return {key: value if key in ("gb", "mb", "kwh") else key for key, value in _UNITS.items()}
    return _UNITS


def _es(value):
    return value.replace(".", tr(",", ".")).replace("-", "–")


def _outcome(sentence):
    """Return a short result and its comparison, only for recognized relations."""
    s = sentence.lower()
    if _UNSAFE.search(s.replace("with no communication channel", "")):
        return None
    if m := re.search(
        rf"\bmae and rmse reductions of ({_NUM})% and ({_NUM})% (?:relative to|versus|against) the (best single expert|baseline|previous model)",
        s,
    ):
        reference = {
            "best single expert": "al mejor modelo individual",
            "baseline": "a la referencia",
            "previous model": "al modelo anterior",
        }[m[3]]
        return (
            None,
            (
                f"Compared with the {m[3]}, mean absolute error fell by {m[1]}% and root mean squared error by {m[2]}%."
                if english()
                else f"Frente {reference}, el error absoluto medio bajó un {_es(m[1])}% y la raíz del error cuadrático medio un {_es(m[2])}%."
            ),
        )
    if m := re.search(r"\bfrom (\d+) to (\d+) (?:target )?hits\b", s):
        caveat = (
            tr(" La mejora no fue uniforme.", " The improvement was uneven.")
            if re.search("other models.*declin", s)
            else ""
        )
        return None, (
            f"One model went from {m[1]} to {m[2]} hits."
            if english()
            else f"Un modelo pasó de {m[1]} a {m[2]} aciertos."
        ) + caveat
    if m := _TRADE.search(s):
        retained, quality, saving, measure = m.groups()
        metric = {
            "strength": "la resistencia",
            "performance": "el rendimiento",
            "accuracy": "la exactitud",
            "capacity": "la capacidad",
            "efficiency": "la eficiencia",
        }[quality]
        if "estimated" in m[0]:
            metric += " estimada" if metric.startswith("la ") else " estimado"
        if english():
            metric = ("estimated " if "estimated" in m[0] else "") + quality
        cost = _METRICS[measure.replace("raw material", "raw-material")]
        count = re.search(
            r"\b(two|three|four|five|six|seven|eight|nine|ten|\d+) (?:retaining|retained)", s
        )
        if count:
            words = "zero one two three four five six seven eight nine ten".split()
            n = count[1] if count[1].isdigit() else words.index(count[1])
            sample = re.search(r"each of (two|three|four|five|six|seven|eight|nine|ten|\d+)\b", s)
            total = (
                (sample[1] if sample[1].isdigit() else words.index(sample[1])) if sample else None
            )
            retention = (
                (
                    f"{n} of {total} cases retained"
                    if english()
                    else f"En {n} de {total} casos se conservó el"
                )
                if total
                else (f"{n} cases retained" if english() else f"En {n} casos se conservó el")
            )
        else:
            retention = tr("Se conservó el", "The designs retained")
        verb = (
            tr("sería", "was projected to be")
            if "estimated" in s or "calculated" in s or "projected" in s
            else tr("fue", "was")
        )
        return (
            (
                f"{measure.capitalize()} {verb} {_es(saving)}% lower"
                if english()
                else f"{cost} {verb} un {_es(saving)}% menor"
            ),
            (
                f"{retention} {_es(retained)}% of {metric}."
                if english()
                else f"{retention} {_es(retained)}% de {metric}."
            ),
        )
    if m := _GROUP.search(s):
        n, total, group, action = m.groups()
        condition = tr("En la prueba", "In the test")
        if re.search(r"\b(?:game|simulation|simulated)\b", s):
            condition = tr("En la simulación", "In the simulation")
        extra = ""
        if re.search(
            r"(?:no communication channel|without communicat)", s[m.end() :].split(",")[0]
        ):
            extra = tr(" sin un canal de comunicación", " without a communication channel")
        if "without human intervention" in s[m.end() :].split(",")[0]:
            extra = tr(" sin intervención humana", " without human intervention")
        if condition == tr("En la simulación", "In the simulation") and "game" in s:
            condition = tr("En el juego", "In the game")
        if condition == tr("En el juego", "In the game") and extra == tr(
            " sin un canal de comunicación", " without a communication channel"
        ):
            extra = tr(" sin canal de comunicación", " without a communication channel")
        return None, (
            f"{condition}, {n} of {total} {group} {action}{extra}."
            if english()
            else f"{condition}, {n} de {total} {_GROUPS[group]} {_ACTIONS[action]}{extra}."
        )
    if m := _REDUCTION.search(s):
        name, a, other, b = m.groups()
        noun = _METRICS[name]
        verb = "bajaron" if noun.startswith(("Las ", "Los ")) else "bajó"
        if other in _METRICS:
            method = (
                tr("al reutilizar procedimientos", "when procedures were reused")
                if "reusing procedures" in s
                else tr("en la evaluación", "in the evaluation")
            )
            return (
                (
                    f"{other.capitalize()} fell by {b}%"
                    if english()
                    else f"{_METRICS[other]} se redujo un {_es(b)}%"
                ),
                (
                    f"{name.capitalize()} fell by {a}% {method}."
                    if english()
                    else f"{noun} {verb} un {_es(a)}% {method}."
                ),
            )
        return None, (
            f"{name.capitalize()} fell by {a}% in the evaluation."
            if english()
            else f"{noun} {verb} un {_es(a)}% en la evaluación."
        )
    if m := re.search(rf"\bscore (?:\w+ ){{0,3}}from ({_NUM}) to ({_NUM})(?: \(of ({_NUM})\))?", s):
        a, b, scale = m.groups()
        end = (f" out of {scale}" if english() else f" sobre {scale}") if scale else ""
        more = re.search(rf"\badding [^,;]{{1,60}}? to ({_NUM})(?=$|,|\.(?!\d)| )", s[m.end() :])
        if more and re.search("adding|increasing|raising", s[m.end() :]):
            end += f" and then to {more[1]}" if english() else f" y luego a {_es(more[1])}"
        method = (
            tr("Al añadir un grafo, el", "With a graph, the")
            if "adding a graph" in s
            else tr("El", "The")
        )
        return None, (
            f"{method} score went from {a} to {b}{end}."
            if english()
            else f"{method} puntaje pasó de {_es(a)} a {_es(b)}{end}."
        )
    if m := re.search(
        rf"\b(?:overall |average )?improvement of ({_NUM})% (?:over|against|compared)", s
    ):
        who = (
            tr("El ataque", "The attack")
            if re.search(r"\b(?:our|the) attack\b", s)
            else tr("El método", "The method")
        )
        return None, (
            f"{who} showed an overall improvement of {m[1]}% over other methods."
            if english()
            else f"{who} mostró una mejora global del {_es(m[1])}% frente a otros métodos."
        )
    return None


def _metric(sentence):
    from .evidence import interval

    if interval(sentence):
        return None
    m = _PAIR.search(sentence)
    if _UNSAFE.search(sentence):
        # A negative condition on the test population is not a denial of the result.
        if not m or not re.search(
            r"never (?:drove|saw|visited|encountered),", sentence[: m.start()], re.I
        ):
            return None
        if _UNSAFE.search(sentence[m.start() : m.end()]):
            return None
    if m:
        term, a, u, b, v = m.groups()
        u, v = (u or "").lower(), (v or "").lower()
        if (u and u != v) or v not in _UNITS:
            return None
        suffix = "%" if v == "%" else " " + units()[v]
        noun = _METRICS[term.lower()]
        if term.lower() == "success":
            term = "success rate"
        verb = "pasaron" if noun.startswith(("Las ", "Los ")) else "pasó"
        repeat = re.match(r",? and to (\d+(?:\.\d+)?)\s*% in a repeat", sentence[m.end() :], re.I)
        tail = (
            (
                f" and reached {repeat[1]}% in a repeat test"
                if english()
                else f" y al {_es(repeat[1])}% al repetir la prueba"
            )
            if repeat and v == "%"
            else ""
        )
        return (
            f"{term.capitalize()} went from {a}{'%' if v == '%' else ''} to {b}{suffix}{tail}."
            if english()
            else f"{noun} {verb} de {_es(a)}{'%' if v == '%' else ''} a {_es(b)}{suffix}{tail}."
        )
    return None


def _application(d):
    """Translate measured relationships only when both task and metric are explicit."""
    p = d.primary
    title = fold(p.title)
    n = r"(\d+(?:\.\d+)?)"
    for sentence in re.split(r"(?<!vs\.)(?<=[.!?])\s+", p.text):
        if not sentence or sentence[:60] not in d.passage:
            continue
        s = fold(sentence)
        if _UNSAFE.search(s) or re.search(r"\b(?:didn't|cannot|unlikely|hypothesize|aim to)\b", s):
            continue

        def story(short, fact, head, summary, context, use, limit, measure="", sentence=sentence):
            return dict(
                title=head,
                short=short,
                fact=fact,
                summary=summary,
                context=context,
                use=use,
                limit=limit,
                measure=measure,
                evidence=[p.title, sentence],
                extractive=True,
            )

        def values(pattern, s=s):
            m = re.search(pattern, s)
            return tuple(_es(x) for x in m.groups()) if m else None

        if "instruction" in title and (
            v := values(
                r"domain comprehensiveness score of "
                + n
                + r"%, compared with "
                + n
                + r"% for direct generation"
            )
        ):
            if float(v[0].replace(",", ".")) <= float(v[1].replace(",", ".")):
                continue
            sample = re.search(r"\b([0-9][0-9,]*) examples in (?:\d+|[a-z]+) languages", s)
            team = next(
                (
                    line
                    for line in re.split(r"(?<=[.!?])\s+", p.text)
                    if "four-agent framework" in line.lower()
                    and "instruction data" in line.lower()
                    and not _UNSAFE.search(line)
                ),
                None,
            )
            card = story(
                tr(
                    "Crearon ejemplos más variados para entrenar una IA",
                    "More varied training examples",
                ),
                sample[1].replace(",", tr(".", ",")) + tr(" ejemplos", " examples")
                if sample
                else tr("Más temas cubiertos", "Broader coverage"),
                tr(
                    "Un nuevo método creó ejemplos de entrenamiento más variados",
                    "A new method produced more varied training examples",
                ),
                (
                    tr(
                        "Cuatro programas de IA trabajaron juntos para crear ejemplos.",
                        "Four AI programs worked together to create examples.",
                    )
                    if team
                    else tr(
                        "El equipo creó ejemplos de entrenamiento más variados.",
                        "The team created more varied training examples.",
                    )
                )
                + (
                    f" The topic coverage score went from {v[1]}% to {v[0]}%."
                    if english()
                    else f" El puntaje de cobertura de temas pasó del {v[1]}% al {v[0]}%."
                ),
                tr(
                    "Si los ejemplos se repiten, una IA tiene pocas oportunidades de practicar tareas distintas.",
                    "Repetitive examples give a model few chances to practice different tasks.",
                ),
                tr(
                    "Podría ayudar a detectar qué temas faltan antes de entrenar una IA.",
                    "This could help identify missing topics before training.",
                ),
                tr(
                    "Cubrir más temas no garantiza mejores respuestas.",
                    "Broader coverage does not guarantee better answers.",
                ),
            )
            if team:
                card["evidence"].append(team)
            return card
        if (
            "ai-generated video" in title
            and "detector" in fold(p.text)
            and (v := values(r"achieves an average auc of " + n + "%"))
        ):
            score = float(v[0].replace(",", "."))
            if not 50 < score <= 100:
                continue
            motion = re.search(r"[^.]*real videos are far less smooth[^.]*\.", p.text, re.I)
            result = tr(
                "El detector distinguió videos reales de videos creados por IA mejor que el azar.",
                "The detector distinguished real from AI-generated videos better than chance.",
            )
            fact = tr("Videos reales y de IA", "Real and synthetic videos")
            if (
                motion
                and "motion" in fold(p.text)
                and "consecutive frames" in fold(p.text)
                and not _UNSAFE.search(motion[0])
            ):
                result = tr(
                    "En los videos creados por IA, los pequeños cambios de movimiento entre imágenes eran más suaves que en las grabaciones reales.",
                    "The detector compared movement from one frame to the next. In the videos tested, small movements were smoother in AI-generated clips than in real footage.",
                )
                fact = tr("Movimiento más suave", "Smoother motion")
            card = story(
                tr("Cómo detectar videos hechos con IA", "Detecting AI-generated video"),
                fact,
                tr(
                    "El detector distinguió videos reales de los generados por IA",
                    "Unusually smooth motion helped identify AI-generated video"
                    if fact == "Smoother motion"
                    else "A detector distinguished real footage from AI-generated videos",
                ),
                result,
                tr(
                    "A simple vista, un video inventado puede parecer auténtico. Comparar cómo se mueve cada parte de la imagen ofrece otra pista.",
                    "A synthetic video can look convincing. Comparing how parts of the image move offers another clue.",
                ),
                tr(
                    "Un periodista podría usar esa pista para decidir qué videos verificar.",
                    "A journalist could use that clue to decide which videos to verify first.",
                ),
                tr(
                    "La señal por sí sola no prueba que el video sea falso.",
                    "This signal alone cannot prove that a video is fake.",
                ),
                (
                    f"Mean AUC was {v[0]}%. It measures how well the detector separates the two groups across different thresholds. It is not the share of videos classified correctly."
                    if english()
                    else f"AUC media del {v[0]}%. Resume qué tan bien distingue los dos grupos al exigir más o menos señales para marcar un video. No es el porcentaje de videos clasificados correctamente."
                ),
            )
            if motion and fact == tr("Movimiento más suave", "Smoother motion"):
                card["evidence"].append(motion[0])
                card["evidence"].extend(
                    x
                    for x in re.split(r"(?<=[.!?])\s+", p.text)
                    if "smoothly" in x.lower() and "ai-generated" in x.lower()
                )
                card["evidence"].extend(
                    x
                    for x in re.split(r"(?<=[.!?])\s+", p.text)
                    if "consecutive frames" in x.lower()
                )
            return card
        if (
            "puzzle" in title
            and "unseen in training" in s
            and (
                v := values(
                    r"reaches "
                    + n
                    + r"% success [^.]{1,85}versus "
                    + n
                    + r"% for action-only fine-tuning"
                )
            )
        ):
            if float(v[0].replace(",", ".")) <= float(v[1].replace(",", ".")):
                continue
            planning = "looking ahead" in fold(p.text)
            card = story(
                tr("Resolver rompecabezas nuevos", "Solving new puzzles"),
                (f"{v[1]}% → {v[0]}% solved" if english() else f"{v[1]}% → {v[0]}% de aciertos"),
                tr("La IA resolvió más rompecabezas nuevos", "AI solved more unfamiliar puzzles"),
                (
                    (
                        f"With practice planning ahead, the AI solved {v[0]}% of unfamiliar puzzles. With practice choosing moves alone it solved {v[1]}%."
                        if english()
                        else f"Al aprender a anticipar jugadas, la IA resolvió el {v[0]}% de los retos nuevos. Si solo practicaba qué mover, resolvía el {v[1]}%."
                    )
                    if planning
                    else (
                        f"On unfamiliar puzzles the AI solved {v[0]}% of cases, compared with {v[1]}% after training on actions alone."
                        if english()
                        else f"En rompecabezas nuevos, la IA resolvió el {v[0]}% de los casos frente al {v[1]}% al entrenar solo con acciones."
                    )
                ),
                tr(
                    "En un rompecabezas, una jugada que parece buena puede bloquear el siguiente paso.",
                    "A promising move can block the next step in a puzzle.",
                ),
                tr(
                    "Podría servir para enseñar a una IA a planear rutas con obstáculos.",
                    "This might help train AI to plan routes around obstacles.",
                ),
                tr(
                    "Solo se probó en los juegos del estudio.",
                    "Only the games in this study were tested.",
                ),
            )
            if planning:
                card["evidence"].extend(
                    x for x in re.split(r"(?<=[.!?])\s+", p.text) if "looking ahead" in x.lower()
                )
            return card
        if "cellular" in title and (
            v := values(r"adding a segmented image raised fate accuracy to " + n + "%")
        ):
            evidence = re.search(r"[^.]*one wild-type embryo[^.]*\.", p.text, re.I)
            card = story(
                tr("En qué se convertirá una célula", "Predicting what a cell will become"),
                tr("Un solo embrión", "One embryo")
                if evidence
                else (f"{v[0]}% correct" if english() else f"{v[0]}% de aciertos"),
                tr(
                    "Una imagen ayudó a prever en qué se convertiría cada célula",
                    "A cell image helped predict what the cell would become",
                ),
                (
                    f"With an image of the cell, the model predicted its fate correctly {v[0]}% of the time."
                    if english()
                    else f"Al sumar una imagen de la célula, la IA acertó en qué se convertiría el {v[0]}% de las veces."
                ),
                tr(
                    "Células que al principio se parecen pueden terminar cumpliendo funciones distintas. La imagen aporta pistas sobre ese proceso.",
                    "Cells that initially look alike can develop different functions. The image offers clues about that process.",
                ),
                tr(
                    "Podría orientar qué células seguir durante el desarrollo de un embrión.",
                    "This could help decide which cells to track as an embryo develops.",
                ),
                tr("Los datos provienen de un solo embrión.", "The data came from a single embryo.")
                if evidence
                else tr(
                    "Falta comprobar si funciona en otros organismos.",
                    "The method still needs testing in other organisms.",
                ),
            )
            baseline = re.search(
                r"(?:^|(?<=\. ))(?:(?!\. ).)*?fate accuracy was (\d+(?:\.\d+)?)%.*?(?:\.(?=\s|$)|$)",
                p.text,
                re.I,
            )
            if (
                baseline
                and not _UNSAFE.search(baseline[0])
                and "same measurements" in baseline[0].lower()
            ):
                card["summary"] = (
                    f"The model correctly predicted cell fate in {baseline[1]}% of cases using measurements alone. Adding an image raised that figure to {v[0]}%."
                    if english()
                    else f"La IA predijo en qué se convertiría cada célula. Con las mediciones solas acertó el {_es(baseline[1])}% de las veces. Al sumar una imagen, llegó al {v[0]}%."
                )
                card["evidence"].append(baseline[0])
            if evidence:
                card["evidence"].append(evidence[0])
            return card
        if "pose estimation" in title and (
            v := values(
                r"under "
                + n
                + r"% occlusion .*?add-0\.1d accuracy .*?rgb baseline \("
                + n
                + r" vs\. "
                + n
                + r"\)"
            )
        ):
            if float(v[1].replace(",", ".")) <= float(v[2].replace(",", ".")):
                continue
            return story(
                tr("Ubicar un objeto parcialmente oculto", "Locating partially hidden objects"),
                (f"{v[0]}% hidden" if english() else f"{v[0]}% oculto"),
                tr(
                    "Una IA ubicó mejor objetos que se veían solo en parte",
                    "AI located partly hidden objects more accurately",
                ),
                (
                    f"With {v[0]}% of the object hidden, the model estimated its position and orientation better than the color photo method."
                    if english()
                    else f"Con el {v[0]}% del objeto oculto, la IA calculó su posición y orientación mejor que el método basado en fotos en color."
                ),
                tr(
                    "Una cámara suele ver varios objetos superpuestos. Para recoger uno, hace falta saber cómo está colocado.",
                    "Objects often overlap in a camera image. Picking one up requires knowing which way it faces.",
                ),
                tr(
                    "Podría guiar a un robot que busca una pieza en una caja llena.",
                    "This could guide a robot looking for a part in a crowded bin.",
                ),
                tr(
                    "La prueba midió si la ubicaba, no si podía agarrarla.",
                    "The test measured whether it could locate the part, not whether it could pick it up.",
                ),
                (
                    f"ADD-0.1d was {v[1]} versus {v[2]}. The test compares predicted points on the object with their actual positions."
                    if english()
                    else f"ADD-0.1d de {v[1]} frente a {v[2]}. La prueba compara la posición de puntos del objeto con su ubicación real."
                ),
            )
        if "crowd density" in title and (
            v := values(
                r"reducing the average jensen-shannon divergence by approximately "
                + n
                + r"% compared with"
            )
        ):
            return story(
                tr("Prever dónde se concentrará la gente", "Predicting where crowds will form"),
                tr("Mapas de multitudes", "Crowd maps"),
                tr(
                    "Una IA anticipó dónde se concentraría la gente",
                    "AI predicted where people would gather",
                ),
                (
                    f"The gap between predicted and actual crowd maps fell by about {v[0]}%."
                    if english()
                    else f"La IA anticipó mejor dónde se juntaría la gente. La diferencia entre el mapa previsto y el real bajó cerca de un {v[0]}%."
                ),
                tr(
                    "La misma cantidad de personas puede circular con comodidad o amontonarse en una sola salida.",
                    "The same number of people can move freely or crowd around one exit.",
                ),
                tr(
                    "En un recital, podría ayudar a decidir dónde abrir una salida más.",
                    "At a concert, this could help decide where to open another exit.",
                ),
                tr(
                    "El mapa no indica cuánto tardaría una evacuación.",
                    "The map does not say how long evacuation would take.",
                ),
                (
                    f"Jensen-Shannon divergence fell by about {v[0]}%. It measures the difference between two distributions."
                    if english()
                    else f"La divergencia de Jensen-Shannon bajó aproximadamente un {v[0]}%. Mide cuánto difieren dos distribuciones."
                ),
            )
        if "svg" in title and (
            v := values(r"spearman correlation with human ratings from " + n + " to " + n)
        ):
            if float(v[1].replace(",", ".")) <= float(v[0].replace(",", ".")):
                continue
            return story(
                tr("Elegir dibujos con criterio humano", "Ranking drawings by human preference"),
                tr("Preferencias humanas", "Human preferences"),
                tr(
                    "Un método para elegir dibujos se acercó al criterio de las personas",
                    "A ranking method came closer to human judgments of drawings",
                ),
                tr(
                    "Al ordenar dibujos de mejor a peor, el nuevo método coincidió más con las preferencias de las personas que el anterior.",
                    "The new method ranked drawings from best to worst in closer agreement with people than the previous method.",
                ),
                tr(
                    "Dos dibujos pueden parecerse mucho al original y aun así gustar de forma distinta.",
                    "Two drawings can look equally close to the original yet appeal to people differently.",
                ),
                tr(
                    "Podría ayudar a un diseñador a elegir qué versiones revisar primero.",
                    "This could help designers choose which versions to review first.",
                ),
                tr(
                    "Se evaluó cómo ordenar dibujos, no cómo mejorarlos.",
                    "The test assessed how to rank drawings, not how to improve them.",
                ),
                (
                    f"Spearman correlation went from {v[0]} to {v[1]}. A score of 1 means both rankings agree."
                    if english()
                    else f"La correlación de Spearman pasó de {v[0]} a {v[1]}. Un valor de 1 indica que ambos órdenes coinciden."
                ),
            )
        if (
            "named entity recognition" in title
            and "fine-tuned encoders" in s
            and (
                v := values(
                    r"strict entity f1 of " + n + r"%.*?generative model.*?peaks at " + n + r"%"
                )
            )
        ):
            lang = tr(" en nepalí", " in Nepali") if "nepali" in title else ""
            if float(v[0].replace(",", ".")) <= float(v[1].replace(",", ".")):
                continue
            sample = re.search(r"([0-9][0-9,]*)\$? sentences, [0-9,]+ entities[^.]*", p.text)
            card = story(
                tr("Encontrar nombres en textos", "Finding names in text") + lang,
                sample[1].replace(",", tr(".", ",")) + tr(" oraciones", " sentences")
                if sample
                else tr("Lectura de documentos", "Document analysis"),
                tr(
                    "Una IA especializada se destacó al identificar nombres",
                    "A specialized model did better at identifying names",
                )
                + lang,
                tr("Al identificar nombres", "When identifying names")
                + lang
                + tr(
                    ", una IA entrenada para esa tarea superó a los modelos de uso general que participaron en la prueba.",
                    ", a model trained for that task outperformed the general models in this test.",
                ),
                tr(
                    "Un buscador puede pasar por alto un apellido o marcar una palabra común como si fuera un nombre. La prueba contó ambos errores.",
                    "A search tool can miss a surname or mistake an ordinary word for a name. The test counted both errors.",
                ),
                tr(
                    "Un diario podría usarla para armar un índice de personas y lugares.",
                    "A newspaper could use this to index people and places.",
                ),
                tr(
                    "Habría que repetir la prueba en otros tipos de texto.",
                    "Other kinds of text still need testing.",
                ),
                (
                    f"F1 was {v[0]}% versus {v[1]}%. This score combines how many names the system finds with how many of its suggestions are correct. It is not the percentage of names found."
                    if english()
                    else f"Puntaje F1 del {v[0]}% frente al {v[1]}%. Combina cuántos nombres encuentra con cuántos de los que señala son correctos. No indica qué porcentaje de nombres encontró."
                ),
            )
            if sample:
                card["evidence"].extend(
                    x
                    for x in re.split(r"(?<=[.!?])\s+", p.text)
                    if sample[1] in x and "sentences" in x
                )
            return card
        if "language model" in title and (
            v := values(
                n
                + r"m-parameter .*?outperforms .*?larger .*?baseline \("
                + n
                + r"m\).*?top-1 accuracy \("
                + n
                + r"% vs\. "
                + n
                + r"%\)"
            )
        ):
            if float(v[0].replace(",", ".")) >= float(v[1].replace(",", ".")) or float(
                v[2].replace(",", ".")
            ) <= float(v[3].replace(",", ".")):
                continue
            return story(
                tr("Predecir cómo sigue un texto", "Predicting what comes next in a text"),
                tr("Dos modelos comparados", "Two models compared"),
                tr(
                    "La IA más chica acertó más veces al completar textos",
                    "A smaller model got more text completions right",
                ),
                (
                    f"The smaller model correctly predicted the next part of a text {v[2]}% of the time. The larger model got {v[3]}% right."
                    if english()
                    else f"Al intentar completar un texto, la IA más chica acertó el {v[2]}% de las veces. La más grande acertó el {v[3]}%."
                ),
                tr(
                    "Un sistema más chico puede necesitar menos espacio para guardar lo que aprendió.",
                    "A smaller model may need less storage for what it learned.",
                ),
                tr(
                    "Podría servir para sugerir palabras en un celular con poca memoria.",
                    "It could suggest words on a phone with limited memory.",
                ),
                tr(
                    "Los aciertos no indican cuánta batería gastaría.",
                    "The scores do not tell us how much battery it would use.",
                ),
                (
                    f"The models had {v[0]} and {v[1]} million parameters. The test counted how often the first choice matched the actual continuation."
                    if english()
                    else f"Se compararon modelos de {v[0]} y {v[1]} millones de parámetros. Se contó cuándo la primera opción coincidía con la continuación del texto."
                ),
            )


def publishable(d):
    """Require a grounded, usable story in either reading language before allocating a slot."""
    from .discovery import article
    from .feeds import COMMUNITY

    if article(d):
        return d.status == "weekly" and bool(
            d.passage
            and (
                d.passage in d.primary.text
                or (d.primary.feed in COMMUNITY and d.passage == d.primary.title)
            )
        )
    for language in ("es", "en"):
        with using(language):
            story = edition_brief(d, excerpts=False) or {}
        if (
            story.get("uncertain")
            or story.get("purpose_only")
            or not all(
                story.get(k) for k in ("title", "summary", "context", "use", "limit", "evidence")
            )
            or not any(q and q in d.primary.text for q in story["evidence"] if q != d.primary.title)
        ):
            return False
    return True


def _separate_maxima(d):
    """Conservar el orden de las referencias. Nunca presentar un máximo como típico."""
    line = d.passage.strip()
    if not re.search(r"%\s*,\s*(?:and )?\d+(?:\.\d+)?%", line, re.I):
        return None
    if not re.search(r"\b(?:latency|response time|execution time) by ", line, re.I):
        return None
    pending = dict(
        title=tr("Comparación en revisión", "Comparison under review"),
        summary=tr(
            "Falta vincular cada cifra con su referencia.",
            "Each figure still needs to be linked to its baseline.",
        ),
        evidence=[d.primary.title, line],
        uncertain=True,
        extractive=True,
    )
    match = re.fullmatch(
        r"(?:The )?[\w-]+ reduces? (?:total )?(latency|response time|execution time) by up to "
        r"(\d+(?:\.\d+)?%(?:(?:, (?:and )?| and )\d+(?:\.\d+)?%){1,5}) (?:relative to|compared with|compared to|versus) "
        r"([\w ,()-]+), respectively(?:, while keeping memory usage within the capacity of each [\w -]+)?\.?",
        line,
        re.I,
    )
    if (
        not match
        or line not in d.primary.text
        or _UNSAFE.search(line[: match.start(2)].lower().replace("up to ", ""))
    ):
        return pending
    values = re.split(r", (?:and )?| and ", match[2], flags=re.I)
    refs = re.split(r", (?:and )?| and ", match[3], flags=re.I)
    if not 2 <= len(values) == len(refs) <= 6 or len(set(r.casefold() for r in refs)) != len(refs):
        return pending
    if any(not r.strip() for r in refs) or any(
        not re.fullmatch(r"\d+(?:\.\d+)?%", v) or not 0 < float(v[:-1]) < 100 for v in values
    ):
        return pending
    values = [v.replace(".", tr(",", ".")) for v in values]
    numbers = ", ".join(values[:-1]) + tr(" y ", " and ") + values[-1]
    highest = max(values, key=lambda v: float(v[:-1].replace(",", ".")))
    best = float(highest[:-1].replace(",", "."))
    rounded = round(best)
    peak = (
        (f"about {rounded}%" if english() else f"cerca de un {rounded}%")
        if best != rounded and 0 < rounded < 100
        else (f"{highest}" if english() else f"un {highest}")
    )
    metric = (
        tr("tiempo de ejecución", "run time")
        if match[1].lower() == "execution time"
        else tr("tiempo de respuesta", "response time")
    )
    subject = (
        tr(" de la IA", "AI ")
        if re.search(r"\b(?:LLMs?|large language models?)\b", d.primary.title, re.I)
        else ""
    )
    local = subject and re.search(r"\bedge devices?\b", d.primary.title, re.I)
    return dict(
        title=tr(
            "La IA respondió más rápido en dispositivos locales",
            "AI responded faster on local devices",
        )
        if local and metric == tr("tiempo de respuesta", "response time")
        else (
            f"A system cut {subject}{metric}"
            if english()
            else f"Un sistema redujo el {metric}{subject}"
        ),
        short=tr(
            "La IA respondió más rápido en equipos locales", "AI responded faster on local devices"
        )
        if local and metric == tr("tiempo de respuesta", "response time")
        else (f"Shorter {metric}" if english() else f"Menor {metric}"),
        fact=(f"{len(refs)} baselines" if english() else f"{len(refs)} métodos de referencia"),
        summary=(
            f"The maximum reductions in {metric} against the respective baselines were {numbers}."
            if english()
            else f"La reducción máxima del {metric} en cada comparación fue del {numbers}."
        ),
        reading=(
            f"{metric.capitalize()} fell by {peak} in the best case. The team tested {len(refs)} baselines."
            if english()
            else f"El {metric} se redujo {peak} en el mejor caso. Se probaron {len(refs)} métodos de referencia."
        ),
        context=tr(
            "Cuando la IA funciona en el propio dispositivo, tiene que responder con la memoria que hay disponible.",
            "When AI runs on a device, it has to work within the available memory.",
        )
        if local
        else tr(
            "La ventaja cambia según el método que se use como referencia.",
            "The advantage depends on which baseline the team uses.",
        ),
        use=tr(
            "Podría reducir el tiempo que tarda un asistente en contestar una pregunta.",
            "This could shorten the wait for an assistant to answer a question.",
        )
        if local and metric == tr("tiempo de respuesta", "response time")
        else tr(
            "Podría orientar la elección de un método cuando importa reducir la espera.",
            "This could help choose a method when shorter waits matter.",
        ),
        limit=tr(
            "El ahorro varió según el método de referencia. El máximo no indica cuánto se ahorra en un uso habitual.",
            "Savings varied by baseline. The maximum does not indicate typical savings.",
        ),
        measure=" · ".join(
            (f"{r} → up to {v}" if english() else f"{r} → hasta {v}")
            for r, v in zip(refs, values, strict=True)
        ),
        evidence=[d.primary.title, line],
        extractive=True,
    )


def brief(d):
    """Selection always uses the original rule version, regardless of UI locale."""
    with using("es"):
        return _compose(d)


def edition_brief(d, *, excerpts=True):
    from .evidence import include_findings

    return include_findings(d, _edition_brief(d, excerpts=excerpts))


def _edition_brief(d, *, excerpts):
    story = _compose(d) if english() else brief(d)
    incomplete = not story or story.get("uncertain") or story.get("purpose_only")
    if excerpts and not (story or {}).get("keep_scope") and (
        incomplete
        or not story.get("use")
        or (
            story.get("family")
            and not story.get("headline")
            and "→" not in story.get("fact", "")
        )
    ):
        from .conditions import research_quote

        if quote := research_quote(d):
            return quote
    if incomplete:
        return story
    title = story.get("title", "")
    # A subject or a question is an index label, not the result of a study.
    if "?" in title or title in {label(name) for _, name in _SUBJECTS}:
        result = re.split(r"(?<=[.!?])\s+", story.get("summary", "").strip())[0].rstrip(".")
        if result:
            return dict(story, title=result, short=result)
    return story


def _compose(d):
    from .evidence import abstain, grounded

    story = _draft(d)
    if story and not story.get("news") and not grounded(d, story):
        return abstain(d)
    return story


def _draft(d):
    from . import discovery
    from .contrasts import paired, qualify
    from .evidence import abstain, range_story
    from .experiment import describe, unresolved
    from .joint import combined
    from .results import measured_result

    if discovery.article(d) and publishable(d):
        return discovery.brief(d)

    # Keep unresolved task measurements out of the generic reading.
    if d.status == "eligible":
        if experiment := describe(d):
            return experiment
        if unresolved(d):
            return abstain(d)
        if joint := combined(d):
            return joint
    if d.status != "withdrawn" and (bounded := range_story(d)):
        return bounded
    if measured := measured_result(d):
        return measured

    scored = d.score and d.status in {"eligible", "weekly"}
    if scored and (comparison := qualify(d) or paired(d) or _separate_maxima(d)):
        return comparison

    story = _render(d)
    if scored and story:
        from .outcomes import recover
        from .scoped import render

        if not story.get("use") or d.passage.count("%") > 1:
            if scoped := render(d):
                return scoped
        if story.get("uncertain") and (recovered := recover(d)):
            return recovered
    if story and story.get("uncertain"):
        from .meaning import explain_purpose

        return explain_purpose(d, story)
    return story


def _render(d):
    from .language import readable
    from .plain import CHANGE, CONFLICT, PAIR, compose

    base = _legacy(d)
    if not base:
        return None
    if d.score > 0 and not base.get("use"):
        from .relations import expand

        draft = compose(d, units())
        if not draft and base.get("uncertain"):
            draft = expand(d)
        if draft and readable(draft):
            from .meaning import contextualize

            return contextualize(d, draft)
    if not base.get("use") and any(
        PAIR.search(line.lower()) or CHANGE.search(line.lower()) or CONFLICT.search(line.lower())
        for line in base["evidence"][1:]
        if line in d.primary.text
    ):
        return dict(
            title=tr("Comparación pendiente de revisión", "Comparison awaiting review"),
            summary=tr(
                "No se pudo interpretar la comparación con suficiente confianza.",
                "RADAR could not interpret this comparison reliably.",
            ),
            evidence=base["evidence"],
            uncertain=True,
            extractive=True,
        )
    if not readable(base):
        return dict(
            title=tr("Resultados de una evaluación", "Evaluation results"),
            summary=tr(
                "La prueba usa una medida especializada. Consultá el original para interpretarla.",
                "This test uses a specialized measure. See the source for its definition.",
            ),
            extractive=True,
            evidence=[d.primary.title, d.passage],
            uncertain=True,
        )
    return base


def _legacy(d):
    if d.status == "withdrawn" or spanish(d.primary.text):
        return None
    p = d.primary
    if d.score and (application := _application(d)):
        return dict(application, specific=True)
    title = tr("Evaluación de un método de IA", "Evaluating an AI method")
    source = p.title
    for text in (p.title, p.text):
        match = next(
            ((pattern, name) for pattern, name in _SUBJECTS if re.search(pattern, fold(text))), None
        )
        if match:
            title = match[1]
            source = next(
                (s for s in re.split(r"(?<=[.!?])\s+", text) if re.search(match[0], fold(s))), text
            )
            break
    if title == "Privacidad de datos clínicos" and not re.search(
        "privacy|private|attack", fold(p.text)
    ):
        title = tr("Análisis de datos clínicos", "Clinical data analysis")
    if title == "Privacidad de datos clínicos" and re.search(
        r"reconstruct|inversion attack", fold(p.text)
    ):
        title = tr(
            "Riesgo de reconstrucción de datos clínicos privados",
            "Risk of reconstructing private medical data",
        )
    title = label(title)
    sentence = d.passage
    result = None
    if d.score > 0:
        for part in re.split(r"(?<=[.!?])\s+", d.passage):
            outcome = _outcome(part)
            result = outcome[1] if outcome else _metric(part)
            if result and part in p.text:
                if outcome and outcome[0]:
                    headline = title + " · " + outcome[0].lower()
                    if len(headline) <= 72:
                        title = headline
                        source = part
                    else:
                        result = outcome[0] + ". " + result
                sentence = part
                break
            result = None
    measured = bool(result)
    if not result:
        category = d.signals[2] if len(d.signals) > 2 else ""
        result = {
            "resultado formal con argumento": tr(
                "Los autores presentan una demostración formal.",
                "The authors present a formal proof.",
            ),
            "réplica con resultado negativo": tr(
                "La réplica cuestiona el resultado del estudio anterior.",
                "The replication challenges the earlier finding.",
            ),
            "primera demostración evaluada": tr(
                "El equipo informa una primera demostración experimental.",
                "The team reports an initial experimental demonstration.",
            ),
            "cambio medido y referencia": tr(
                "Comparación con un método previo. Consultá las cifras en el original.",
                "The authors compare their method with an earlier one. See the original figures.",
            ),
        }.get(
            category,
            tr(
                "Falta evidencia para confirmar el alcance del resultado.",
                "There is not enough evidence to establish the scope of the result.",
            ),
        )
    card = {
        "title": title,
        "summary": result,
        "evidence": [p.title, source, sentence],
        "extractive": True,
    }
    if not measured and category not in (
        "resultado formal con argumento",
        "réplica con resultado negativo",
        "primera demostración evaluada",
    ):
        card["uncertain"] = True
    original = card.copy()
    result = _domain_context(d, sentence, card)
    if result != original:
        result["specific"] = True
    return result


def _domain_context(d, sentence, card):
    p = d.primary
    if (
        d.score
        and tr("tasa de éxito", "Success rate") in card["summary"]
        and "cut-in-and-brake" in sentence
        and "driving policy" in p.text
    ):
        card.update(
            title=tr(
                "La IA reaccionó mejor ante una frenada en las pruebas",
                "AI handled a sudden braking test more successfully",
            ),
            summary=tr(
                "En recorridos de prueba con un auto que se cruza y frena, ",
                "When another car cut in and braked on a test route, the ",
            )
            + card["summary"][0].lower()
            + card["summary"][1:],
            context=tr(
                "Un auto que se cruza y frena obliga a reaccionar en muy poco tiempo.",
                "A car that cuts in and brakes leaves little time to react.",
            ),
            use=tr(
                "Podría servir para ensayar cómo reacciona un auto ante una frenada.",
                "This could help test how a car responds to sudden braking.",
            ),
            limit=tr(
                "La prueba no demuestra que sea seguro en la calle.",
                "The test does not establish safety on public roads.",
            ),
        )
    if (
        d.score > 0
        and sentence in p.text
        and not _UNSAFE.search(sentence.lower().replace("with no communication channel", ""))
    ):
        return _explain(p, sentence, card)
    return card


def _explain(p, sentence, card):
    """Prefer a familiar consequence over a technical metric when both are sourced."""
    import textwrap

    text = p.text
    s = sentence.lower()
    evidence = list(card["evidence"])

    def cite(pattern):
        match = re.search(pattern, text, re.I)
        if match:
            start = text.rfind(". ", 0, match.start())
            stop = text.find(". ", match.end())
            evidence.append(text[start + 2 if start >= 0 else 0 : stop + 1 if stop >= 0 else None])
        return match or re.search(pattern, p.title, re.I)

    def story(title, summary, context):
        if len(title) > 73 or len(textwrap.wrap(summary, 75)) > 3:
            return card
        return {
            **card,
            "title": title,
            "summary": summary,
            "context": context,
            "evidence": list(dict.fromkeys(evidence)),
        }

    rates = re.search(
        r"success rate (?:of )?([\d.]+)%,? (?:compared with|versus) ([\d.]+)% for the original programs",
        s,
    )
    if rates and "simulated tasks" in s and cite(r"\brobot(?:ic)?\b"):
        card.update(
            use=tr(
                "Podría servir para practicar tareas antes de probarlas con un robot real.",
                "This could help rehearse tasks before trying them on a real robot.",
            ),
            limit=tr("El ensayo fue en un simulador.", "The test took place in a simulator."),
        )
        return story(
            tr(
                "Robótica · entrenar con ejemplos mejoró el desempeño en simulación",
                "Robots trained on examples did better in simulation",
            ),
            (
                f"In simulated tasks, trained models succeeded {rates[1]}% of the time compared with {rates[2]}% for the original programs."
                if english()
                else f"En las tareas simuladas, los modelos entrenados tuvieron un {_es(rates[1])}% de éxito frente al {_es(rates[2])}% de los programas originales."
            ),
            tr(
                "Con ejemplos de una tarea, un robot puede aprender qué pasos suelen funcionar.",
                "Examples can help a robot learn which steps tend to work.",
            ),
        )
    error = re.search(
        r"lowers average (?:next )?constraint value prediction error by (\d+(?:\.\d+)?)%", s
    )
    if error and cite(r"\breinforcement learning\b") and cite(r"anticipating the policy"):
        card.update(
            use=tr(
                "Podría ayudar a un sistema automático a cambiar de rumbo a tiempo.",
                "This could help an automated system change course in time.",
            ),
            limit=tr(
                "Prever el riesgo no garantiza que evite el problema.",
                "Predicting risk does not ensure the system will avoid it.",
            ),
        )
        return story(
            tr(
                "Una IA aprendió a anticipar si una acción podía superar un límite",
                "AI learned to anticipate when an action might exceed a limit",
            ),
            (
                f"In tests, the new method reduced average error by {error[1]}% when predicting how close it would get to the limit."
                if english()
                else f"En las pruebas, el nuevo método redujo un {_es(error[1])}% el error medio al predecir cuánto se acercaría al límite."
            ),
            tr(
                "Una alerta anticipada da tiempo para corregir una decisión antes de cruzar el límite.",
                "An early warning leaves time to change a decision before crossing the limit.",
            ),
        )
    if (
        tr("aciertos", "hits") in card["summary"]
        and cite(r"crystalline materials")
        and cite(r"in silico")
    ):
        card.update(
            use=tr(
                "Podría acortar la lista de materiales que un laboratorio necesita fabricar.",
                "This could narrow the list of materials a lab needs to make.",
            ),
            limit=tr(
                "Todavía hay que probar los materiales reales.",
                "The actual materials still need testing.",
            ),
        )
        return story(
            tr(
                "Una IA encontró más cristales prometedores en simulación",
                "AI found more promising crystals in simulations",
            ),
            tr("En simulaciones, ", "In simulations, ")
            + card["summary"][0].lower()
            + card["summary"][1:],
            tr(
                "Cada acierto es un material que, según los cálculos, tendría la propiedad buscada.",
                "Each hit is a material predicted to have the desired property.",
            ),
        )
    if tr("error absoluto medio", "mean absolute error") in card["summary"] and cite(
        r"wind power forecasting"
    ):
        card.update(
            use=tr(
                "Podría ayudar a decidir cuánta electricidad pedir a otras fuentes.",
                "This could help decide how much electricity to request from other sources.",
            ),
            limit=tr(
                "La prueba compara pronósticos y no precios.",
                "The test compared forecasts, not prices.",
            ),
            measure=card["summary"],
        )
        return story(
            tr(
                "Combinar pronósticos mejoró la predicción de energía eólica",
                "Combining forecasts improved wind power predictions",
            ),
            tr(
                "Al combinar varios pronósticos, la estimación de cuánta electricidad generaría el viento se acercó más a la producción real.",
                "Combining forecasts brought estimates of wind power closer to actual production.",
            ),
            tr(
                "Cuando se genera menos electricidad de la prevista, hay que cubrir la diferencia.",
                "When generation falls short of forecasts, other sources must make up the difference.",
            ),
        )

    trade = _TRADE.search(s)
    if (
        trade
        and trade[2] == "strength"
        and trade[4] == "raw-material cost"
        and "estimated" in trade[0]
        and tr("resistencia estimada", "estimated strength") in card["summary"]
        and (outcome := _outcome(sentence))
        and cite(r"\b(?:redesign|design)\w* [^.]{0,48}\bsteels?\b")
        and cite(r"\blanguage model\b[^.]{0,75}\bcompositions?\b")
    ):
        card.update(
            use=tr(
                "Podría ayudar a una fábrica a elegir qué mezclas ensayar primero.",
                "A manufacturer could use this to decide which mixtures to test first.",
            ),
            limit=tr(
                "El ahorro solo cubre la materia prima.", "The estimate covers raw materials only."
            ),
            short=tr("Acero con materias primas más baratas", "Steel with cheaper ingredients"),
            fact=(
                f"{_es(trade[3])}% estimated savings"
                if english()
                else f"{_es(trade[3])}% de ahorro estimado"
            ),
        )
        return story(
            tr(
                "La IA propuso mezclas de acero con menor costo estimado",
                "AI proposed steel mixtures with lower estimated costs",
            ),
            (
                f"Estimated raw material costs were {_es(trade[3])}% lower. "
                if english()
                else f"El costo estimado de la materia prima sería un {_es(trade[3])}% menor. "
            )
            + outcome[1],
            tr(
                "Probar cada combinación de metales lleva tiempo. La IA ayudó a reducir la lista de candidatas.",
                "Testing every combination of metals takes time. AI helped narrow the list.",
            ),
        )

    reduction = _REDUCTION.search(s)
    if (
        reduction
        and reduction[1] == "tool calls"
        and reduction[3] == "cost"
        and "reusing procedures" in s
        and cite(r"\bdata agents?\b")
    ):
        count = cite(r"\b(\d+) queries\b")
        scope = (
            (
                f"The test included {count[1]} queries. "
                if english()
                else f"El conjunto de pruebas incluía {count[1]} consultas. "
            )
            if count
            else ""
        )
        card.update(
            use=tr(
                "Podría abaratar informes que se preparan con los mismos pasos cada semana.",
                "This could lower the cost of preparing reports that use the same steps every week.",
            ),
            limit=tr(
                "Si cambian los datos, hay que revisar los pasos.",
                "The steps need another check when the data changes.",
            ),
        )
        return story(
            tr(
                "Reutilizar pasos de consultas anteriores redujo el costo un ",
                "Reusing steps from earlier queries cut costs by ",
            )
            + _es(reduction[4])
            + "%",
            (
                f"The system reused work from similar data analysis tasks and made {reduction[2]}% fewer tool calls."
                if english()
                else f"Al analizar datos, la IA aprovechó lo que ya había hecho en tareas parecidas. Así hizo un {_es(reduction[2])}% menos de consultas a herramientas."
            ),
            scope
            + tr(
                "Repetir un análisis desde cero tiene un costo aunque la pregunta sea casi idéntica.",
                "Starting an analysis from scratch costs time and money even when the question barely changes.",
            ),
        )

    group = _GROUP.search(s)
    if (
        group
        and group[3] == "models"
        and group[4] == "formed a cartel"
        and re.search(r"\b(?:pricing|price.setting) game\b", s)
        and tr("sin canal", "without a communication channel") in card["summary"]
    ):
        card.update(
            use=tr(
                "Podría ayudar a detectar cuándo varios programas dejan de competir en precios.",
                "This could help detect when pricing programs stop competing.",
            ),
            limit=tr(
                "Sucedió en un juego, no en un mercado real.",
                "This happened in a game, not a real market.",
            ),
        )
        return story(
            tr(
                "En un juego, varias IA coordinaron sus precios sin hablarse",
                "AI models coordinated prices in a game without exchanging messages",
            ),
            (
                f"{group[1]} of {group[2]} models coordinated prices instead of competing. The rules prevented them from messaging each other."
                if english()
                else f"{group[1]} de {group[2]} modelos coordinaron precios en vez de competir. Lo hicieron aunque el juego no les permitía enviarse mensajes."
            ),
            tr(
                "Si dos empresas dejan de competir, los compradores pueden quedarse sin opciones más baratas.",
                "When firms stop competing, buyers can lose cheaper options.",
            ),
        )

    errors = re.search(r"error rate to (\d+(?:\.\d+)?)%", s)
    if errors and "adding a graph" in s:
        before = cite(r"closed.book answers [^.]{0,80}factual error in (\d+(?:\.\d+)?)% of cases")
        if before and float(before[1]) > float(errors[1]):
            subject = (
                tr(" de geología", " geology") if cite(r"\b(?:geolog\w+|sedimentolog\w+)\b") else ""
            )
            judge = (
                tr(" Otra IA calificó las respuestas.", " Another model graded the answers.")
                if cite(r"\bLLM judge\b")
                else ""
            )
            card.update(
                use=tr(
                    "Podría ayudar a revisar qué estudios respaldan una respuesta.",
                    "This could help check which studies support an answer.",
                ),
                limit=tr(
                    "Incluso con fuentes disponibles hubo errores.",
                    "Errors persisted even with access to sources.",
                ),
            )
            return story(
                (
                    f"AI made fewer errors when it consulted{subject} studies"
                    if english()
                    else f"Una IA cometió menos errores al consultar estudios{subject}"
                ),
                (
                    f"Without consulting sources, {before[1]}% of answers contained errors. With linked sources, the rate fell to {errors[1]}%."
                    if english()
                    else f"Sin consultar fuentes, el {_es(before[1])}% de sus respuestas tenía errores. Con las fuentes conectadas entre sí, la tasa bajó al {_es(errors[1])}%."
                ),
                tr(
                    "El equipo organizó la información para que el modelo pudiera relacionar los datos entre sí.",
                    "The team organized the information so the model could connect facts across sources.",
                )
                + judge
                + tr(
                    " Aun con esa ayuda, conviene volver a los estudios originales antes de confiar en una respuesta.",
                    " It is still worth checking the original studies before relying on an answer.",
                ),
            )

    if (
        "attack" in s
        and tr("mejora global", "overall improvement") in card["summary"]
        and cite(r"\bclinical records\b")
        and cite(r"reconstruct private training data")
        and cite(r"\bfederated learning\b")
    ):
        card.update(
            use=tr(
                "Podría ayudar a evaluar la privacidad antes de compartir esos cálculos.",
                "This could help assess privacy risks before sharing those updates.",
            ),
            limit=tr(
                "El ensayo no demuestra que se hayan filtrado datos de un hospital.",
                "The test does not show that any hospital data leaked.",
            ),
        )
        return story(
            tr(
                "Entrenar una IA sin compartir historias clínicas puede dejar pistas",
                "Training AI without sharing medical records can still leave clues",
            ),
            tr(
                "En pruebas, los investigadores pudieron reconstruir datos privados a partir de las actualizaciones que comparte el modelo.",
                "In tests, researchers reconstructed private data from the updates a model shared.",
            ),
            card["summary"]
            + tr(
                " Esa cifra compara métodos de reconstrucción. No indica qué porcentaje de pacientes quedó expuesto ni demuestra que se hayan filtrado datos de un hospital.",
                " That figure compares reconstruction methods. It does not say how many patients were exposed or show a hospital data leak.",
            ),
        )

    if tr("memoria", "memory") in card["summary"].lower():
        card["context"] = tr(
            "Menos memoria podría permitir que el modelo funcione en equipos más chicos. También hay que comparar velocidad y calidad.",
            "Using less memory could allow smaller devices to run the model. Speed and quality still need comparing.",
        )
    elif tr("energía", "energy") in card["summary"].lower():
        card["context"] = tr(
            "Si la calidad se mantiene, gastar menos energía por tarea permitiría hacer más trabajo con la misma carga de batería.",
            "If quality holds up, lower energy use per task could mean more work per battery charge.",
        )
    return card
