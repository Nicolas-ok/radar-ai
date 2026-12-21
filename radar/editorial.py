"""One offline editorial path for feed records, the demo and JSON evaluation."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from .conditions import body_terms, conflicts, qualifiers
from .core import (
    Decision,
    EvidenceWindow,
    Item,
    canonical_url,
    clean,
    fold,
    normalize_work,
    parse_time,
    utc,
)
from .plain import notation

ORIGINALS = {"preprint", "journal", "lab"}
KINDS = ORIGINALS | {"news", "community"}
WINDOW = timedelta(hours=72)


def _identity(item: Item) -> str:
    work = normalize_work(item.work_id)
    if work:
        return work
    inferred = normalize_work(item.url) or ""
    return inferred if inferred.startswith(("doi:", "arxiv:")) else ""


def _tie(item: Item) -> tuple:
    # Neither the number of articles nor their incoming order breaks ties.
    return (
        _identity(item),
        canonical_url(item.url),
        item.text,
        item.title,
        item.kind,
        item.source,
        item.id,
    )


_STOP = set(
    [
        "with",
        "from",
        "this",
        "that",
        "than",
        "for",
        "and",
        "are",
        "the",
        "our",
        "con",
        "del",
        "por",
        "las",
        "los",
        "una",
        "para",
        "que",
        "como",
        "sobre",
        "entre",
    ]
)


def _words(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]{3,}", fold(text))) - _STOP


def _signature(item: Item) -> tuple:
    title = _words(item.title)
    body = _words(item.text[:1200])
    figures = set(re.findall(r"\b\d+(?:[.,]\d+)?", item.text[:1200]))
    return title, body, figures, qualifiers(item.title), body_terms(item.text)


def _similar(one: tuple, two: tuple) -> bool:
    a, x, m, left, left_body = one
    b, y, n, right, right_body = two
    if left != right or conflicts(left_body, right_body):
        return False
    common = len(a & b)
    same_title = common >= 4 and common >= 0.75 * len(a | b)
    shared = len(x & y)
    same_body = shared >= 12 and shared >= 0.8 * len(x | y)
    same_result = len(m & n) >= 2 and shared >= 4
    return (same_body and common >= 2) or (same_title and same_result)


def _groups(items: list[Item]) -> list[list[Item]]:
    """Use a unique strong identity first. Avoid transitive fuzzy clusters."""
    groups: list[list[Item]] = []
    explicit: dict[str, int] = {}
    urls = defaultdict(set)
    titles = defaultdict(set)
    signatures = {}
    ordered = sorted(items, key=lambda i: (not _identity(i), i.kind not in ORIGINALS, _tie(i)))
    for item in ordered:
        work = _identity(item)
        url = canonical_url(item.url)
        group = explicit.get(work)
        sig = _signature(item)
        if not work:
            candidates = urls.get(url, set())
            if not candidates:
                nearby = set().union(*(titles.get(w, set()) for w in sig[0]))
                candidates = {j for j in nearby if _similar(sig, signatures[j])}
            if len(candidates) == 1:
                group = next(iter(candidates))
        if group is None:
            group = len(groups)
            groups.append([])
            if work:
                explicit[work] = group
            signatures[group] = sig
            for word in sig[0]:
                titles[word].add(group)
        groups[group].append(item)
        if url:
            urls[url].add(group)
    return groups


def _terms(expression: str) -> re.Pattern:
    return re.compile(r"\b(?:" + expression + r")\b")


_AI = _terms(
    r"backpropagation|retropropagacion|mixture.of.experts|language agents?|agentic.rl|language.model(s)?|redes convolucionales|convolutional networks?|"
    r"vision.language models?|vision.language.action models?|large multimodal models?|neural networks?|deep (?:reinforcement|representation) learning|convolutional neural networks?|graph neural networks?|generative adversarial networks?|large reasoning models?|"
    r"ai|ia|artificial intelligence|inteligencia artificial|deep learning|machine learning|"
    r"reinforcement learning|aprendizaje (?:automatico|profundo|por refuerzo)|neural(?! (?:activity|circuits?|tissue|cells?|pathways?|responses?|recordings?|signals?)\b)|"
    r"neuronal(?:es)?|llms?|language models?|modelos? de lenguaje|"
    r"(?<!current )(?<!power )(?<!electric )transformers?|"
    r"computer vision|vision por computadora|vision artificial|generative models?|"
    r"modelos? generativos?|diffusion models?|modelos? de difusion|"
    r"deep networks?|learned (?:polic\w+|controllers?)|agentes? autonomos?|"
    r"autonomous agents?|multimodal models?|foundation models?|graph networks?"
)
_PROMOTION = _terms(
    r"buy (?:now|our|my)|compra (?:ahora|mi|nuestro)|descuento|discount code|"
    r"coupon|cupon|affiliate link|enlace de afiliado|limited (?:seats|spots)|"
    r"cupos limitados|inscribite|enroll now|book a demo|reserva tu lugar|"
    r"sponsored (?:post|content)|contenido patrocinado|pay now|register today|"
    r"inscribase|oferta exclusiva|matriculate|compralo|promocion por tiempo limitado"
)
_WITHDRAWN = _terms(
    r"(?:we|(?:the )?authors?|editors?|journal|publisher) (?:have |has |hereby )*"
    r"(?:withdraw|retract)(?:n|ed|s)?|"
    r"(?:paper|article|work|study|preprint|manuscript) (?:has been |was |is )"
    r"(?:withdrawn|retracted)|(?:retraction|withdrawal) (?:notice|of)|"
    r"(?:withdrawn|retracted) by (?:the |its )?(?:authors?|journal|editors?)|"
    r"(?:retirado|retractado) por (?:la |los |sus )?(?:autores|revista|editores)|"
    r"(?:autores|revista|editores) (?:han |ha )?(?:retiraron|retiran|retiro|retirado|"
    r"retractan|retractaron|se retractan)|retiramos (?:el|este) (?:articulo|trabajo)|"
    r"(?:articulo|trabajo|estudio|preprint) (?:fue |ha sido )?(?:retractado|retirado)|"
    r"(?:aviso de )?retractacion (?:del|de)"
)
_THEORY = _terms(r"prove|proved|proof of|establish|demostramos|probamos|demostracion (?:de|formal)")
_FORMAL = _terms(
    r"theorem|bounds?|impossibility|conjecture|guarantees?|convergence|"
    r"teorema|cotas?|limites? (?:inferior|superior)|imposibilidad|conjetura|"
    r"convergencia|complejidad|np-hard|decidability|optimality"
)
_ARGUMENT = _terms(
    r"proof|construction|induction|reduction|counterexample|assumptions?|"
    r"prueba formal|demostracion|construccion|induccion|reduccion|contraejemplo|hipotesis"
)
_TEST = _terms(
    r"test(?:ed|s|ing)?|trial\w*|evaluat\w+|experiments?|experimentally|benchmark\w*|"
    r"prospective|controlled|randomized|randomised|blind|measured|validated|replicat\w+|"
    r"datasets?|real.world|field studies|physical|patients?|"
    r"ensayos?|experiment\w+|pruebas?|evalu\w+|medimos|mediciones|valid\w+|"
    r"probamos|comprobamos|replica\w*|ciega\w*|aleatoriz\w+|pacientes|fisicos?"
)
# Specific target or task. Words such as "model", "data" and "improvement"
# are deliberately insufficient. These are cues, not a scientific ontology.
_TASK = _terms(
    r"detect\w+|diagnos\w+|predict\w+|forecast\w+|estim\w+|classif\w+|"
    r"recogni\w+|segment\w+|monitor\w+|locat\w+|retriev\w+|identif\w+|"
    r"translat\w+|transcri\w+|synthesi\w+|design\w+|discover\w+|"
    r"autonom\w+|robot\w*|controller\w*|reasoning|inference|planning|"
    r"train(?:ing|ed)|navigation|grasp\w*|programming|coding|"
    r"failures?|fall\w*|warnings?|alarms?|errors?|accuracy|precision|recall|"
    r"energy|memory|latency|throughput|comput\w+|runtime|bandwidth|storage|"
    r"protein\w*|molecul\w+|material\w*|drug\w*|patient\w*|weather|"
    r"predec\w+|anticip\w+|predic\w+|pronostic\w+|clasific\w+|reconoc\w+|"
    r"localiz\w+|tradu\w+|sintetiz\w+|disen\w+|descubri\w+|defect\w+|"
    r"razonamiento|inferencia|planific\w+|entrenamiento|navegacion|"
    r"alerta\w*|avisos?|alarmas?|fallas?|errores|respuestas?|exactitud|"
    r"energia|memoria|latencia|tiempo|consumo|almacenamiento|pacientes?|"
    r"diagnost\w+|falla\w*|tareas?|tasks?|solv\w+|resolv\w+"
)
_AFFINITY = _terms(
    r"scien\w+|physic\w+|chemical|protein\w*|climate|energy|medical|"
    r"clinical|patients?|engineering|mathemat\w+|material\w*|robot\w*|"
    r"autonom\w+|reasoning|hardware|memory|inference|planning|weather|"
    r"cientific\w+|fisic\w+|quimic\w+|clima\w*|energia|medic\w+|"
    r"clinico|pacientes?|ingenieria|matematic\w+|razonamiento|memoria|"
    r"inferencia|planific\w+"
)
_UNTESTED = _terms(
    r"(?:did not|didn.t|never) (?:test|measure|evaluate) (?:this|our|or|any)|"
    r"(?:test\w*|evaluation|trials?) [^.]{0,48}(?:pending|planned|forthcoming)|"
    r"hypothetical|not yet (?:evaluated|tested)|no evaluation|"
    r"(?:pruebas?|evaluacion) [^.]{0,48}(?:pendiente\w*|prevista\w*)|"
    r"sin (?:pruebas|evaluacion)|no (?:se )?ha (?:probado|evaluado)|hipotetic\w+"
)
_EFFECT = _terms(
    r"reduc\w*|increas\w+|decreas\w+|improv\w+|lower\w*|higher|cut|cuts|dropped|"
    r"fell|raised|rose|grew|outperform\w*|surpass\w*|beat\w*|halv\w+|double\w*|"
    r"speedups?|faster|slower|less|fewer|save\w*|more accurate|boost\w*|gain\w*|"
    r"redu\w+|disminu\w+|aument\w+|mejor\w*|baj\w+|subi\w+|cayo|pas\w+|"
    r"super\w+|duplic\w+|aceler\w+|menos|mas rapid\w+|ahorr\w+"
)
_COMPARE = _terms(
    r"compared|versus|vs|baseline\w*|instead of|prior (?:method|work|system)|"
    r"previous|over (?:the |a )?(?:best|existing|standard|current|strong\w*)|"
    r"than|against|relative to|state.of.the.art|"
    r"frente (?:a|al)|respecto|en comparacion|comparado\w*|en lugar de|"
    r"anterior\w*|metodo habitual|linea (?:de )?base|en contraste con|que el"
)
_CONTEXT = _terms(
    r"same|matched|unchanged|without (?:losing|loss|sacrificing)|at fixed|"
    r"equal|holding|misma\w*|mismo\w*|igual|sin (?:perdida|perder|sacrificar)|"
    r"manteniendo|controlad\w+|a paridad"
)
_REPLICATION = _terms(
    r"replicat(?:e[ds]?|ing)|replication (?:study|experiment|attempt)|reproduc(?:e[ds]?|ing)|re.assess\w*|re.evaluat\w+|"
    r"replica(?:mos|ron|do|da|r)|repetimos|reevalua\w+|reanaliza\w+"
)
_NULL = _terms(
    r"disappear\w*|vanish\w*|fail(?:ed|s)? to (?:replicate|reproduce)|"
    r"no (?:longer|significant|statistically|measurable|reliable|advantage|benefit|gain)|"
    r"does not (?:hold|generalize)|desaparec\w+|dejo de ser|no (?:se )?"
    r"(?:replico|reprodujo|sostuvo|encontramos|pudimos reproducir|hallamos)|"
    r"sin (?:ventaja|diferencias?|mejoras?)"
)
_CONTROL = _terms(
    r"contamin\w+|leakage|control\w*|held.out|training|previously reported|"
    r"published|original|previ\w+|entrenamiento|duplicad\w+|separ\w+|"
    r"independent\w*|independiente\w*|sesgo\w*|signific\w+"
)
_FIRST = _terms(
    r"first|previously impossible|never before|for the first time|por primera vez|"
    r"primer\w*|antes (?:inviable|imposible)|hasta ahora imposible"
)
_OBSERVED = _terms(
    r"solved|completed|achieved|identified|discovered|confirmed|verified|synthesized|"
    r"demonstrated|performed|detected|recovered|constructed|designed|succeeded|"
    r"logr\w+|resolv\w+|complet\w+|identific\w+|descubri\w+|verific\w+|"
    r"demostr\w+|sintetiz\w+|confirm\w+|detecto|realizo|obtuv\w+"
)
_DENIAL = _terms(
    r"(?:does|did|could|would|may|can) not|cannot|didn.t|doesn.t|"
    r"failed to (?!replicate|reproduce)\w+|"
    r"could|may|might|would|will|plan to|expect to|we hope|projected|"
    r"no (?:se |ha |hemos )?(?:redu\w+|mejor\w+|super\w+|aument\w+|"
    r"logr\w+|hubo|pud\w+|demostr\w+|fue)|podri\w+|esperamos|planeamos|"
    r"earlier (?:papers|reports)|prior work|otros estudios|estudios previos"
)
_FIELD = _terms(
    r"prospective|physical|real.world|field (?:trial|test|evaluation)|"
    r"operating|deployed|clinical|on.site|patients?|randomi[sz]ed|blind|ciego|ciega|"
    r"en servicio|en (?:el )?campo|plantas|fisic\w+|clinico|aleatoriz\w+|"
    r"pacientes?|prospectiv\w+|en (?:la )?practica|hospital\w*|invernaderos?"
)
_PHYSICAL = _terms(
    r"(?:we |researchers )(?:fabricated|cast|manufactured|synthesized|built and tested)|"
    r"field trials?|prospective trials?|physical (?:robot|trials?)|randomized controlled trial|"
    r"fabricamos|sintetizamos|ensayo de campo|prueba de campo|ensayo clinico"
)
_SAVINGS = _terms(
    r"energy consumption|raw.material costs?|tool calls|inference cost|"
    r"consumo de energia|costo de inferencia|latencia|latency|peak memory"
)
_TRACE = _terms(r"protocol\w*|code|codigo|datos|scripts?|per.trial|per.site|dataset\w*|videos?")
_UNIT = r"(?:%|[a-zA-Z]{1,14})?"
_NUM = r"\d+(?:[.,]\d+)?"
_PAIR = re.compile(
    r"\b(?:from|de|del)\s+(" + _NUM + r")\s*" + _UNIT + r"\s+(?:to|a|al)\s+(" + _NUM + r")"
)
_DELTA = re.compile(r"(" + _NUM + r")\s*(%|×|x\b|fold\b|(?:percentage )?points?\b|puntos?\b)")
_SPLIT = re.compile(r"(?<=[.!?])\s+")


_MULTIPLE = _terms(r"halved|doubled|tripled|a la mitad|duplico|triplico")
_LIMIT = _terms(
    r"not (?:tested|evaluated)|excluded|limited to|did not evaluate|"
    r"no (?:se )?(?:evalu\w+|probamos)|solo (?:se )?evalu\w+|exclu\w+"
)


def _number(value: str) -> float:
    return float(value.replace(",", "."))


def _material(sentence: str) -> bool:
    """An effect size is necessary here, but never sufficient on its own."""
    sentence = re.sub(r"\$(\d+(?:\.\d+)?)\$(?=\s+(?:percentage )?points?\b)", r"\1", sentence)
    if pair := _PAIR.search(sentence):
        before, after = map(_number, pair.groups())
        return before != after and abs(after - before) >= 0.1 * max(before, after)
    for match in _DELTA.finditer(sentence):
        amount, unit = match.groups()
        if unit == "%":
            # A level (or a confidence interval) is not a measured difference.
            before = sentence[: match.start()]
            after = sentence[match.end() :]
            relative = re.match(
                r"\s+(?:(?:relative|average|overall|absolute)\s+)?(?:lower|higher|fewer|less|more|faster|slower|better|worse|improvement|increase|decrease|reduction|gain|drop|savings?|menos|mas|de mejora)\b",
                after,
            )
            change = re.search(
                r"\b(?:by|reduction of|increase of|improvement of|gain of|decrease of|drop of|bajo un|disminuyo un|se redujo un|mejoro un|aumento un|reduccion de(?:l)?|ahorro de(?:l)?)\s+(?:(?:up to|at least|around|approximately|over|about|more than|an average of|hasta|un)\s+)*$",
                before,
            )
            if change and re.match(r"\s+of\b", after):
                change = None
            if not relative and not change:
                continue
        threshold = 1.5 if unit in {"x", "×", "fold"} else 5
        if _number(amount) >= threshold:
            return True
    return bool(_MULTIPLE.search(sentence))


@dataclass(frozen=True)
class _Reading:
    status: str
    reasons: tuple[str, ...]
    signals: tuple[str, ...]
    passage: str
    score: int = 0
    windows: tuple[EvidenceWindow, ...] = ()


_RATE = re.compile(
    r"\b(?:success rate|accuracy|error rate|tasa de exito|tasa de error) (?:of |de )?"
    r"(\d+(?:[.,]\d+)?)\s*%,? (?:compared (?:with|to)|versus|frente a|vs\.?) "
    r"(\d+(?:[.,]\d+)?)\s*% (?:for|with|del|de|con)\b"
)
_METHOD = re.compile(
    r"\b(?:introduce|propose|present|proponemos|presentamos) [^.!?()]{2,85}\(([A-Z][A-Z0-9-]{1,11})\)"
)


def _review(item: Item) -> _Reading:
    from .discovery import RELEASE, excerpt

    review = _scientific(item)
    if (
        item.kind in {"news", "lab"}
        and review.status in {"reject", "follow"}
        and not _PROMOTION.search(fold(item.title + " " + item.text))
    ):
        passage = excerpt(item)
        if passage:
            return _Reading("weekly", (), (RELEASE,) if item.kind == "lab" else (), passage, 11)
    return review


def _scientific(item: Item) -> _Reading:
    text = fold(item.text)
    body = fold(item.title) + ". " + text
    excerpt = item.text[:360] or item.title
    if item.kind not in ORIGINALS:
        return _Reading("reject", ("Falta una fuente primaria.",), (), excerpt)
    if _PROMOTION.search(body):
        return _Reading("reject", ("El contenido promueve una venta.",), (), excerpt)
    if not _AI.search(body):
        return _Reading("reject", ("Sin vínculo comprobable con IA.",), (), excerpt)
    clues = ["fuente primaria", "intervención de IA"]
    if len(text.split()) < 15:
        return _Reading(
            "follow", ("Contenido insuficiente para contrastar.",), tuple(clues), excerpt
        )
    sentences = _SPLIT.split(item.text)
    offsets = [0, *(match.end() for match in _SPLIT.finditer(item.text))]
    normalized = [notation(fold(sentence)) for sentence in sentences]
    findings = []
    for i, result in enumerate(normalized):
        proof = _THEORY.search(result) and _FORMAL.search(result)
        negative = _NULL.search(re.sub(r"\bnon[- ](?:vanish|disappear)\w*", "", result))
        first = _FIRST.search(result) and _OBSERVED.search(result)
        pair = _RATE.search(result)
        direct = False
        if pair:
            a, b = map(_number, pair.groups())
            direct = max(a, b) <= 100 and abs(a - b) >= max(5, 0.1 * max(a, b))
        effect = direct or (_EFFECT.search(result) and _material(result))
        if not (proof or negative or first or effect):
            continue
        if _DENIAL.search(result) or len(_words(result)) < 4:
            continue
        start = max(0, i - 2)
        context = " ".join(normalized[start : i + 2])
        if not _AI.search(context):
            # Bind a distant evaluation to an explicitly introduced method.
            linked = _AI.search(fold(item.title)) and any(
                re.search(r"\b" + re.escape(m[1]) + r"\b", sentences[i])
                for m in _METHOD.finditer(" ".join(sentences[:i]))
            )
            trained = (
                direct
                and _AI.search(text)
                and re.search(r"\b(?:train|trained|learned|entrenamos)\b", context)
            )
            if not (linked or trained):
                continue
        if re.search(r"\b(?:unrelated|sin relacion|independientemente del modelo)\b", result):
            continue
        proof = proof and _ARGUMENT.search(context)
        negative = negative and _REPLICATION.search(context) and _CONTROL.search(context)
        evaluated = (
            _TEST.search(context) or (direct and "simulated tasks" in context)
        ) and not _UNTESTED.search(context)
        first = first and evaluated and re.search(r"\d+", context)
        effect = (
            effect
            and evaluated
            and _TASK.search(context)
            and (_COMPARE.search(context) or _PAIR.search(result))
        )
        if not (proof or negative or first or effect):
            continue
        if proof:
            category = "resultado formal con argumento"
        elif negative:
            category = "réplica con resultado negativo"
        elif first:
            category = "primera demostración evaluada"
        else:
            category = "cambio medido y referencia"
        signals = [*clues, category]
        score = 10
        field = _FIELD.search(context) and not re.search(
            r"real.world datasets?|clinical records|simulat(?:or|ion|ed)|in silico", context
        )
        if _PHYSICAL.search(context) and not re.search(r"simulated|simulacion|in silico", context):
            score += 9
            signals.append("prueba física o ensayo identificado")
        elif proof or negative or first or field:
            score += 5
            if field:
                signals.append("contexto de campo o ensayo")
        if _CONTEXT.search(context) or proof or negative:
            score += 3
            if _CONTEXT.search(context):
                signals.append("condición comparable explícita")
        if (
            effect
            and _SAVINGS.search(result)
            and not re.search(
                r"(?:matched|unchanged|same|igual) (?:latency|memory|energy|cost|latencia|consumo)",
                result,
            )
        ):
            score += 4
            signals.append("consumo de recursos medido")
        if (
            effect
            and re.search(r"overall improvement|mejora global", result)
            and not _PAIR.search(result)
        ):
            score -= 3
            signals.append("métrica agregada de interpretación limitada")
        cohort = re.search(
            r"\b(\d{1,7}) (?:out of|of|de) (\d{1,7}) (?:models?|agents?|systems?|robots?|subjects?|participants?|patients?|modelos?|agentes?|sistemas?|personas?|pacientes?)\b",
            context,
        )
        if cohort and int(cohort[1]) <= int(cohort[2]) and int(cohort[2]) >= 2:
            score += 4
            signals.append("frecuencia con denominador explícito")
        if _TRACE.search(text):
            score += 2
            signals.append("menciona material de evaluación")
        if _PAIR.search(result):
            score += 1
        if _AFFINITY.search(context):
            score += 1
            signals.append("tema prioritario")
        window = " ".join(sentences[start : i + 2])
        begin = 0 if len(window) <= 480 else window.find(sentences[i])
        limits = next(
            (s for s, n in zip(sentences, normalized, strict=True) if _LIMIT.search(n)), ""
        )
        reasons = ("Límite declarado · " + limits,) if limits else ()
        last = min(i + 1, len(sentences) - 1)
        span = EvidenceWindow(offsets[i], offsets[i] + len(sentences[i]), offsets[start],
                              offsets[last] + len(sentences[last]), score)
        findings.append(
            _Reading("eligible", reasons, tuple(signals), window[begin : begin + 480], score, (span,))
        )
    if findings:
        winner = max(findings, key=lambda r: r.score)
        return replace(winner, windows=tuple(r.windows[0] for r in findings))
    if _TEST.search(text):
        clues.append("menciona una evaluación")
    reason = "No se pudo vincular la tarea con un resultado material respaldado."
    return _Reading(
        "follow" if _TEST.search(text) or _FIRST.search(text) else "reject",
        (reason,),
        tuple(clues),
        excerpt,
    )


def _decision(group: list[Item], now: datetime, assess, arrival, include_week=False) -> Decision:
    originals = [i for i in group if i.kind in ORIGINALS]
    if not originals:
        from .feeds import DIGEST

        originals = [i for i in group if i.kind == "news" and i.feed in DIGEST]
    available = [i for i in originals if i.published_at and i.published_at <= now]
    dated = (i.published_at for i in group if i.published_at and i.published_at <= now)
    published = (
        min(dated)
        if available
        else min((i.published_at for i in originals if i.published_at), default=None)
    )
    members = tuple(group)
    for item in originals:
        if item.published_at and item.published_at > now:
            continue
        if _WITHDRAWN.search(fold(item.title + " " + item.text)):
            return Decision(
                item,
                members,
                "withdrawn",
                ("Retiro explícito de la fuente.",),
                (),
                item.text[:480] or item.title,
                0,
                published,
            )
    # Preserve all versions for dates, notices and provenance. In the archive a
    # correction from the same publisher supersedes the former claim.
    current = available or originals or group
    if arrival:
        # A new undated version can correct a *known* original, never start its clock.
        if available:
            current = available + [
                i
                for i in originals
                if not i.published_at
                and i.version
                and any(_identity(i) and _identity(i) == _identity(v) for v in available)
            ]
        latest = {}
        for item in sorted(current, key=lambda i: arrival[i.id]):
            url = (_identity(item) if item.version else None) or canonical_url(item.url)
            prev = latest.get(url)
            if (
                prev
                and re.fullmatch(r"v[0-9]{1,8}", prev.version)
                and re.fullmatch(r"v[0-9]{1,8}", item.version)
            ):
                if int(item.version[1:]) < int(prev.version[1:]):
                    continue
            if not prev or item.text or not prev.text:
                latest[url] = item
        current = list(latest.values())
    readings = [(item, assess(item)) for item in current]
    primary, review = max(
        readings,
        key=lambda pair: (
            pair[1].score,
            pair[1].status == "follow",
            len(pair[0].text),
            pair[0].published_at.isoformat() if pair[0].published_at else "",
        ),
    )
    status, reasons = review.status, review.reasons
    if not published:
        status, reasons = (
            "follow" if originals else "reject",
            ("Sin fecha verificable de publicación primaria.", *reasons),
        )
    elif not available:
        status, reasons = "follow", ("Fecha futura.", *reasons)
    elif (
        now - published > WINDOW
        and include_week
        and now - published <= timedelta(days=7)
        and status in {"eligible", "weekly"}
        and not all(re.fullmatch(r"v(?:[2-9]|\d{2,})", i.version) for i in available)
    ):
        status = "weekly"
    elif now - published > WINDOW:
        status, reasons = "reject", ("Publicación original de más de 72 horas.", *reasons)
    elif all(re.fullmatch(r"v(?:[2-9]|\d{2,})", i.version) for i in available):
        status, reasons = "follow", ("Falta la fecha de la versión inicial.", *reasons)
    return Decision(
        primary,
        members,
        status,
        tuple(reasons),
        review.signals,
        review.passage,
        review.score,
        published,
        review.windows,
    )


def decide(
    items: list[Item], as_of: datetime, assess=None, *, include_week=False
) -> list[Decision]:
    now = utc(as_of)
    arrival = {item.id: i for i, item in enumerate(items)} if assess else {}
    results = [
        _decision(group, now, assess or _review, arrival, include_week) for group in _groups(items)
    ]
    rank = {"weekly": 0, "eligible": 0, "follow": 1, "reject": 2, "withdrawn": 3}
    return sorted(results, key=lambda d: (rank[d.status], -d.score, _tie(d.primary)))


def _decode(raw: dict, seen: set[str]) -> Item:
    strings = ("id", "kind", "url", "source", "title", "text")
    if not isinstance(raw, dict) or not all(isinstance(raw.get(k), str) for k in strings):
        raise ValueError("Se esperan id, kind, source, url, title y text de tipo string")
    if raw["kind"] not in KINDS or not raw["source"].strip() or not raw["url"].strip():
        raise ValueError("Tipo de fuente, procedencia o URL inválidos")
    if not raw["id"] or raw["id"] in seen:
        raise ValueError("id vacío o repetido")
    seen.add(raw["id"])
    if "published_at" not in raw or "work_id" not in raw:
        raise ValueError("Se requieren published_at y work_id, admiten null")
    work = raw["work_id"]
    if work is not None and not isinstance(work, str):
        raise ValueError("work_id debe ser un string o null")
    version = ""
    if (
        (_identity_value := normalize_work(work or raw["url"]))
        and _identity_value.startswith("arxiv:")
        and (match := re.search(r"(v\d+)(?:\.pdf)?$", work or raw["url"], re.IGNORECASE))
    ):
        version = match[1].lower()
    return Item(
        raw["id"],
        clean(raw["source"]),
        raw["kind"],
        parse_time(raw["published_at"]),
        raw["url"],
        work,
        clean(raw["title"]),
        clean(raw["text"]),
        version,
        raw.get("feed", "") if isinstance(raw.get("feed", ""), str) else "",
    )


def evaluate(payload: dict) -> dict:
    if (
        not isinstance(payload, dict)
        or "as_of" not in payload
        or not isinstance(payload.get("items"), list)
    ):
        raise ValueError("Se espera un objeto con as_of e items (lista)")
    now = parse_time(payload.get("as_of"))
    if not now:
        raise ValueError("Falta as_of con zona horaria")
    items = []
    seen: set[str] = set()
    for index, raw in enumerate(payload["items"]):
        try:
            items.append(_decode(raw, seen))
        except ValueError as exc:
            raise ValueError(f"items[{index}] • {exc}") from exc
    eligible = [d for d in decide(items, now) if d.status == "eligible"]
    return {
        "selected": [
            {"primary": d.primary.id, "members": [i.id for i in d.members]} for d in eligible[:5]
        ]
    }
