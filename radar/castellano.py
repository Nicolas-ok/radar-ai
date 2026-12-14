"""Extractive Spanish briefs. No external inference and no ranking decisions."""

import re

from .core import fold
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


def _es(value):
    return value.replace(".", ",").replace("-", "–")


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
            f"Frente {reference}, el error absoluto medio bajó un {_es(m[1])}% y la raíz del error cuadrático medio un {_es(m[2])}%.",
        )
    if m := re.search(r"\bfrom (\d+) to (\d+) (?:target )?hits\b", s):
        caveat = " La mejora no fue uniforme." if re.search("other models.*declin", s) else ""
        return None, f"Un modelo pasó de {m[1]} a {m[2]} aciertos." + caveat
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
                f"En {n} de {total} casos se conservó el"
                if total
                else f"En {n} casos se conservó el"
            )
        else:
            retention = "Se conservó el"
        verb = "sería" if "estimated" in s or "calculated" in s or "projected" in s else "fue"
        return (
            f"{cost} {verb} un {_es(saving)}% menor",
            f"{retention} {_es(retained)}% de {metric}.",
        )
    if m := _GROUP.search(s):
        n, total, group, action = m.groups()
        condition = "En la prueba"
        if re.search(r"\b(?:game|simulation|simulated)\b", s):
            condition = "En la simulación"
        extra = ""
        if re.search(
            r"(?:no communication channel|without communicat)", s[m.end() :].split(",")[0]
        ):
            extra = " sin un canal de comunicación"
        if "without human intervention" in s[m.end() :].split(",")[0]:
            extra = " sin intervención humana"
        if condition == "En la simulación" and "game" in s:
            condition = "En el juego"
        if condition == "En el juego" and extra == " sin un canal de comunicación":
            extra = " sin canal de comunicación"
        return None, f"{condition}, {n} de {total} {_GROUPS[group]} {_ACTIONS[action]}{extra}."
    if m := _REDUCTION.search(s):
        name, a, other, b = m.groups()
        noun = _METRICS[name]
        verb = "bajaron" if noun.startswith(("Las ", "Los ")) else "bajó"
        if other in _METRICS:
            method = (
                "al reutilizar procedimientos" if "reusing procedures" in s else "en la evaluación"
            )
            return (
                f"{_METRICS[other]} se redujo un {_es(b)}%",
                f"{noun} {verb} un {_es(a)}% {method}.",
            )
        return None, f"{noun} {verb} un {_es(a)}% en la evaluación."
    if m := re.search(rf"\bscore (?:\w+ ){{0,3}}from ({_NUM}) to ({_NUM})(?: \(of ({_NUM})\))?", s):
        a, b, scale = m.groups()
        end = f" sobre {scale}" if scale else ""
        more = re.search(rf"\badding [^,;]{{1,60}}? to ({_NUM})(?=$|,|\.(?!\d)| )", s[m.end() :])
        if more and re.search("adding|increasing|raising", s[m.end() :]):
            end += f" y luego a {_es(more[1])}"
        method = "Al añadir un grafo, el" if "adding a graph" in s else "El"
        return None, f"{method} puntaje pasó de {_es(a)} a {_es(b)}{end}."
    if m := re.search(
        rf"\b(?:overall |average )?improvement of ({_NUM})% (?:over|against|compared)", s
    ):
        who = "El ataque" if re.search(r"\b(?:our|the) attack\b", s) else "El método"
        return None, f"{who} mostró una mejora global del {_es(m[1])}% frente a otros métodos."
    return None


def _metric(sentence):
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
        suffix = "%" if v == "%" else " " + _UNITS[v]
        noun = _METRICS[term.lower()]
        verb = "pasaron" if noun.startswith(("Las ", "Los ")) else "pasó"
        repeat = re.match(r",? and to (\d+(?:\.\d+)?)\s*% in a repeat", sentence[m.end() :], re.I)
        tail = f" y al {_es(repeat[1])}% al repetir la prueba" if repeat and v == "%" else ""
        return f"{noun} {verb} de {_es(a)}{'%' if v == '%' else ''} a {_es(b)}{suffix}{tail}."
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
                "Crearon ejemplos más variados para entrenar una IA",
                sample[1].replace(",", ".") + " ejemplos" if sample else "Más temas cubiertos",
                "Un nuevo método creó ejemplos de entrenamiento más variados",
                (
                    "Cuatro programas de IA trabajaron juntos para crear ejemplos."
                    if team
                    else "El equipo creó ejemplos de entrenamiento más variados."
                )
                + f" El puntaje de cobertura de temas pasó del {v[1]}% al {v[0]}%.",
                "Si los ejemplos se repiten, una IA tiene pocas oportunidades de practicar tareas distintas.",
                "Podría ayudar a detectar qué temas faltan antes de entrenar una IA.",
                "Cubrir más temas no garantiza mejores respuestas.",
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
            result = (
                "El detector distinguió videos reales de videos creados por IA mejor que el azar."
            )
            fact = "Videos reales y de IA"
            if (
                motion
                and "motion" in fold(p.text)
                and "consecutive frames" in fold(p.text)
                and not _UNSAFE.search(motion[0])
            ):
                result = "En los videos creados por IA, los pequeños cambios de movimiento entre imágenes eran más suaves que en las grabaciones reales."
                fact = "Movimiento más suave"
            card = story(
                "Cómo detectar videos hechos con IA",
                fact,
                "El detector distinguió videos reales de los generados por IA",
                result,
                "A simple vista, un video inventado puede parecer auténtico. Comparar cómo se mueve cada parte de la imagen ofrece otra pista.",
                "Un periodista podría usar esa pista para decidir qué videos verificar.",
                "La señal por sí sola no prueba que el video sea falso.",
                f"AUC media del {v[0]}%. Resume qué tan bien distingue los dos grupos al exigir más o menos señales para marcar un video. No es el porcentaje de videos clasificados correctamente.",
            )
            if motion and fact == "Movimiento más suave":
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
                "Resolver rompecabezas nuevos",
                f"{v[1]}% → {v[0]}% de aciertos",
                "La IA resolvió más rompecabezas nuevos",
                (
                    f"Al aprender a anticipar jugadas, la IA resolvió el {v[0]}% de los retos nuevos. Si solo practicaba qué mover, resolvía el {v[1]}%."
                    if planning
                    else f"En rompecabezas nuevos, la IA resolvió el {v[0]}% de los casos frente al {v[1]}% al entrenar solo con acciones."
                ),
                "En un rompecabezas, una jugada que parece buena puede bloquear el siguiente paso.",
                "Podría servir para enseñar a una IA a planear rutas con obstáculos.",
                "Solo se probó en los juegos del estudio.",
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
                "En qué se convertirá una célula",
                "Un solo embrión" if evidence else f"{v[0]}% de aciertos",
                "Una imagen ayudó a prever en qué se convertiría cada célula",
                f"Al sumar una imagen de la célula, la IA acertó en qué se convertiría el {v[0]}% de las veces.",
                "Células que al principio se parecen pueden terminar cumpliendo funciones distintas. La imagen aporta pistas sobre ese proceso.",
                "Podría orientar qué células seguir durante el desarrollo de un embrión.",
                "Los datos provienen de un solo embrión."
                if evidence
                else "Falta comprobar si funciona en otros organismos.",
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
                    f"La IA predijo en qué se convertiría cada célula. Con las mediciones solas acertó el {_es(baseline[1])}% de las veces. Al sumar una imagen, llegó al {v[0]}%."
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
                "Ubicar un objeto parcialmente oculto",
                f"{v[0]}% oculto",
                "Una IA ubicó mejor objetos que se veían solo en parte",
                f"Con el {v[0]}% del objeto oculto, la IA calculó su posición y orientación mejor que el método basado en fotos en color.",
                "Una cámara suele ver varios objetos superpuestos. Para recoger uno, hace falta saber cómo está colocado.",
                "Podría guiar a un robot que busca una pieza en una caja llena.",
                "La prueba midió si la ubicaba, no si podía agarrarla.",
                f"ADD-0.1d de {v[1]} frente a {v[2]}. La prueba compara la posición de puntos del objeto con su ubicación real.",
            )
        if "crowd density" in title and (
            v := values(
                r"reducing the average jensen-shannon divergence by approximately "
                + n
                + r"% compared with"
            )
        ):
            return story(
                "Prever dónde se concentrará la gente",
                "Mapas de multitudes",
                "Una IA anticipó dónde se concentraría la gente",
                f"La IA anticipó mejor dónde se juntaría la gente. La diferencia entre el mapa previsto y el real bajó cerca de un {v[0]}%.",
                "La misma cantidad de personas puede circular con comodidad o amontonarse en una sola salida.",
                "En un recital, podría ayudar a decidir dónde abrir una salida más.",
                "El mapa no indica cuánto tardaría una evacuación.",
                f"La divergencia de Jensen-Shannon bajó aproximadamente un {v[0]}%. Mide cuánto difieren dos distribuciones.",
            )
        if "svg" in title and (
            v := values(r"spearman correlation with human ratings from " + n + " to " + n)
        ):
            if float(v[1].replace(",", ".")) <= float(v[0].replace(",", ".")):
                continue
            return story(
                "Elegir dibujos con criterio humano",
                "Preferencias humanas",
                "Un método para elegir dibujos se acercó al criterio de las personas",
                "Al ordenar dibujos de mejor a peor, el nuevo método coincidió más con las preferencias de las personas que el anterior.",
                "Dos dibujos pueden parecerse mucho al original y aun así gustar de forma distinta.",
                "Podría ayudar a un diseñador a elegir qué versiones revisar primero.",
                "Se evaluó cómo ordenar dibujos, no cómo mejorarlos.",
                f"La correlación de Spearman pasó de {v[0]} a {v[1]}. Un valor de 1 indica que ambos órdenes coinciden.",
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
            lang = " en nepalí" if "nepali" in title else ""
            if float(v[0].replace(",", ".")) <= float(v[1].replace(",", ".")):
                continue
            sample = re.search(r"([0-9][0-9,]*)\$? sentences, [0-9,]+ entities[^.]*", p.text)
            card = story(
                "Encontrar nombres en textos" + lang,
                sample[1].replace(",", ".") + " oraciones" if sample else "Lectura de documentos",
                "Una IA especializada se destacó al identificar nombres" + lang,
                "Al identificar nombres"
                + lang
                + ", una IA entrenada para esa tarea superó a los modelos de uso general que participaron en la prueba.",
                "Un buscador puede pasar por alto un apellido o marcar una palabra común como si fuera un nombre. La prueba contó ambos errores.",
                "Un diario podría usarla para armar un índice de personas y lugares.",
                "Habría que repetir la prueba en otros tipos de texto.",
                f"Puntaje F1 del {v[0]}% frente al {v[1]}%. Combina cuántos nombres encuentra con cuántos de los que señala son correctos. No indica qué porcentaje de nombres encontró.",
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
                "Predecir cómo sigue un texto",
                "Dos modelos comparados",
                "La IA más chica acertó más veces al completar textos",
                f"Al intentar completar un texto, la IA más chica acertó el {v[2]}% de las veces. La más grande acertó el {v[3]}%.",
                "Un sistema más chico puede necesitar menos espacio para guardar lo que aprendió.",
                "Podría servir para sugerir palabras en un celular con poca memoria.",
                "Los aciertos no indican cuánta batería gastaría.",
                f"Se compararon modelos de {v[0]} y {v[1]} millones de parámetros. Se contó cuándo la primera opción coincidía con la continuación del texto.",
            )


def publishable(d):
    return not (brief(d) or {}).get("uncertain")


def _separate_maxima(d):
    """Conservar el orden de las referencias. Nunca presentar un máximo como típico."""
    line = d.passage.strip()
    if not re.search(r"%\s*,\s*(?:and )?\d+(?:\.\d+)?%", line, re.I):
        return None
    if not re.search(r"\b(?:latency|response time|execution time) by ", line, re.I):
        return None
    pending = dict(
        title="Comparación en revisión",
        summary="Falta vincular cada cifra con su referencia.",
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
    values = [v.replace(".", ",") for v in values]
    numbers = ", ".join(values[:-1]) + " y " + values[-1]
    highest = max(values, key=lambda v: float(v[:-1].replace(",", ".")))
    best = float(highest[:-1].replace(",", "."))
    rounded = round(best)
    peak = f"cerca de un {rounded}%" if best != rounded and 0 < rounded < 100 else f"un {highest}"
    metric = (
        "tiempo de ejecución" if match[1].lower() == "execution time" else "tiempo de respuesta"
    )
    subject = (
        " de la IA"
        if re.search(r"\b(?:LLMs?|large language models?)\b", d.primary.title, re.I)
        else ""
    )
    local = subject and re.search(r"\bedge devices?\b", d.primary.title, re.I)
    return dict(
        title="La IA respondió más rápido en dispositivos locales"
        if local and metric == "tiempo de respuesta"
        else f"Un sistema redujo el {metric}{subject}",
        short="La IA respondió más rápido en equipos locales"
        if local and metric == "tiempo de respuesta"
        else f"Menor {metric}",
        fact=f"{len(refs)} métodos de referencia",
        summary=f"La reducción máxima del {metric} en cada comparación fue del {numbers}.",
        reading=f"El {metric} se redujo {peak} en el mejor caso. Se probaron {len(refs)} métodos de referencia.",
        context="Cuando la IA funciona en el propio dispositivo, tiene que responder con la memoria que hay disponible."
        if local
        else "La ventaja cambia según el método que se use como referencia.",
        use="Podría reducir el tiempo que tarda un asistente en contestar una pregunta."
        if local and metric == "tiempo de respuesta"
        else "Podría orientar la elección de un método cuando importa reducir la espera.",
        limit="El ahorro varió según el método de referencia. El máximo no indica cuánto se ahorra en un uso habitual.",
        measure=" · ".join(f"{r} → hasta {v}" for r, v in zip(refs, values, strict=True)),
        evidence=[d.primary.title, line],
        extractive=True,
    )


def brief(d):
    if d.status in {"eligible", "weekly"} and d.score and (comparison := _separate_maxima(d)):
        return comparison
    story = _render(d)
    if d.status in {"eligible", "weekly"} and d.score and story:
        from .scoped import render

        if not story.get("use") or d.passage.count("%") > 1:
            scoped = render(d)
            if scoped:
                return scoped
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

        draft = compose(d, _UNITS)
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
            title="Comparación pendiente de revisión",
            summary="No se pudo interpretar la comparación con suficiente confianza.",
            evidence=base["evidence"],
            uncertain=True,
            extractive=True,
        )
    if not readable(base):
        return dict(
            title="Resultados de una evaluación",
            summary="La prueba usa una medida especializada. Consultá el original para interpretarla.",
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
    title = "Evaluación de un método de IA"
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
        title = "Análisis de datos clínicos"
    if title == "Privacidad de datos clínicos" and re.search(
        r"reconstruct|inversion attack", fold(p.text)
    ):
        title = "Riesgo de reconstrucción de datos clínicos privados"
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
            "resultado formal con argumento": "Los autores presentan una demostración formal.",
            "réplica con resultado negativo": "La réplica cuestiona el resultado del estudio anterior.",
            "primera demostración evaluada": "El equipo informa una primera demostración experimental.",
            "cambio medido y referencia": "Comparación con un método previo. Consultá las cifras en el original.",
        }.get(category, "Falta evidencia para confirmar el alcance del resultado.")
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
        and "tasa de éxito" in card["summary"]
        and "cut-in-and-brake" in sentence
        and "driving policy" in p.text
    ):
        card.update(
            title="La IA reaccionó mejor ante una frenada en las pruebas",
            summary="En recorridos de prueba con un auto que se cruza y frena, "
            + card["summary"][0].lower()
            + card["summary"][1:],
            context="Un auto que se cruza y frena obliga a reaccionar en muy poco tiempo.",
            use="Podría servir para ensayar cómo reacciona un auto ante una frenada.",
            limit="La prueba no demuestra que sea seguro en la calle.",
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
            use="Podría servir para practicar tareas antes de probarlas con un robot real.",
            limit="El ensayo fue en un simulador.",
        )
        return story(
            "Robótica · entrenar con ejemplos mejoró el desempeño en simulación",
            f"En las tareas simuladas, los modelos entrenados tuvieron un {_es(rates[1])}% de éxito frente al {_es(rates[2])}% de los programas originales.",
            "Con ejemplos de una tarea, un robot puede aprender qué pasos suelen funcionar.",
        )
    error = re.search(
        r"lowers average (?:next )?constraint value prediction error by (\d+(?:\.\d+)?)%", s
    )
    if error and cite(r"\breinforcement learning\b") and cite(r"anticipating the policy"):
        card.update(
            use="Podría ayudar a un sistema automático a cambiar de rumbo a tiempo.",
            limit="Prever el riesgo no garantiza que evite el problema.",
        )
        return story(
            "Una IA aprendió a anticipar si una acción podía superar un límite",
            f"En las pruebas, el nuevo método redujo un {_es(error[1])}% el error medio al predecir cuánto se acercaría al límite.",
            "Una alerta anticipada da tiempo para corregir una decisión antes de cruzar el límite.",
        )
    if "aciertos" in card["summary"] and cite(r"crystalline materials") and cite(r"in silico"):
        card.update(
            use="Podría acortar la lista de materiales que un laboratorio necesita fabricar.",
            limit="Todavía hay que probar los materiales reales.",
        )
        return story(
            "Una IA encontró más cristales prometedores en simulación",
            "En simulaciones, " + card["summary"][0].lower() + card["summary"][1:],
            "Cada acierto es un material que, según los cálculos, tendría la propiedad buscada.",
        )
    if "error absoluto medio" in card["summary"] and cite(r"wind power forecasting"):
        card.update(
            use="Podría ayudar a decidir cuánta electricidad pedir a otras fuentes.",
            limit="La prueba compara pronósticos y no precios.",
            measure=card["summary"],
        )
        return story(
            "Combinar pronósticos mejoró la predicción de energía eólica",
            "Al combinar varios pronósticos, la estimación de cuánta electricidad generaría el viento se acercó más a la producción real.",
            "Cuando se genera menos electricidad de la prevista, hay que cubrir la diferencia.",
        )

    trade = _TRADE.search(s)
    if (
        trade
        and trade[2] == "strength"
        and trade[4] == "raw-material cost"
        and "estimated" in trade[0]
        and "resistencia estimada" in card["summary"]
        and (outcome := _outcome(sentence))
        and cite(r"\b(?:redesign|design)\w* [^.]{0,48}\bsteels?\b")
        and cite(r"\blanguage model\b[^.]{0,75}\bcompositions?\b")
    ):
        card.update(
            use="Podría ayudar a una fábrica a elegir qué mezclas ensayar primero.",
            limit="El ahorro solo cubre la materia prima.",
            short="Acero con materias primas más baratas",
            fact=f"{_es(trade[3])}% de ahorro estimado",
        )
        return story(
            "La IA propuso mezclas de acero con menor costo estimado",
            f"El costo estimado de la materia prima sería un {_es(trade[3])}% menor. " + outcome[1],
            "Probar cada combinación de metales lleva tiempo. La IA ayudó a reducir la lista de candidatas.",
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
        scope = f"El conjunto de pruebas incluía {count[1]} consultas. " if count else ""
        card.update(
            use="Podría abaratar informes que se preparan con los mismos pasos cada semana.",
            limit="Si cambian los datos, hay que revisar los pasos.",
        )
        return story(
            "Reutilizar pasos de consultas anteriores redujo el costo un "
            + _es(reduction[4])
            + "%",
            f"Al analizar datos, la IA aprovechó lo que ya había hecho en tareas parecidas. Así hizo un {_es(reduction[2])}% menos de consultas a herramientas.",
            scope
            + "Repetir un análisis desde cero tiene un costo aunque la pregunta sea casi idéntica.",
        )

    group = _GROUP.search(s)
    if (
        group
        and group[3] == "models"
        and group[4] == "formed a cartel"
        and re.search(r"\b(?:pricing|price.setting) game\b", s)
        and "sin canal" in card["summary"]
    ):
        card.update(
            use="Podría ayudar a detectar cuándo varios programas dejan de competir en precios.",
            limit="Sucedió en un juego, no en un mercado real.",
        )
        return story(
            "En un juego, varias IA coordinaron sus precios sin hablarse",
            f"{group[1]} de {group[2]} modelos coordinaron precios en vez de competir. Lo hicieron aunque el juego no les permitía enviarse mensajes.",
            "Si dos empresas dejan de competir, los compradores pueden quedarse sin opciones más baratas.",
        )

    errors = re.search(r"error rate to (\d+(?:\.\d+)?)%", s)
    if errors and "adding a graph" in s:
        before = cite(r"closed.book answers [^.]{0,80}factual error in (\d+(?:\.\d+)?)% of cases")
        if before and float(before[1]) > float(errors[1]):
            subject = " de geología" if cite(r"\b(?:geolog\w+|sedimentolog\w+)\b") else ""
            judge = " Otra IA calificó las respuestas." if cite(r"\bLLM judge\b") else ""
            card.update(
                use="Podría ayudar a revisar qué estudios respaldan una respuesta.",
                limit="Incluso con fuentes disponibles hubo errores.",
            )
            return story(
                f"Una IA cometió menos errores al consultar estudios{subject}",
                f"Sin consultar fuentes, el {_es(before[1])}% de sus respuestas tenía errores. Con las fuentes conectadas entre sí, la tasa bajó al {_es(errors[1])}%.",
                "El equipo organizó la información para que el modelo pudiera relacionar los datos entre sí."
                + judge
                + " Aun con esa ayuda, conviene volver a los estudios originales antes de confiar en una respuesta.",
            )

    if (
        "attack" in s
        and "mejora global" in card["summary"]
        and cite(r"\bclinical records\b")
        and cite(r"reconstruct private training data")
        and cite(r"\bfederated learning\b")
    ):
        card.update(
            use="Podría ayudar a evaluar la privacidad antes de compartir esos cálculos.",
            limit="El ensayo no demuestra que se hayan filtrado datos de un hospital.",
        )
        return story(
            "Entrenar una IA sin compartir historias clínicas puede dejar pistas",
            "En pruebas, los investigadores pudieron reconstruir datos privados a partir de las actualizaciones que comparte el modelo.",
            card["summary"]
            + " Esa cifra compara métodos de reconstrucción. No indica qué porcentaje de pacientes quedó expuesto ni demuestra que se hayan filtrado datos de un hospital.",
        )

    if "memoria" in card["summary"].lower():
        card["context"] = (
            "Menos memoria podría permitir que el modelo funcione en equipos más chicos. También hay que comparar velocidad y calidad."
        )
    elif "energía" in card["summary"].lower():
        card["context"] = (
            "Si la calidad se mantiene, gastar menos energía por tarea permitiría hacer más trabajo con la misma carga de batería."
        )
    return card
