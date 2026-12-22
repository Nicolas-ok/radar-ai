"""Explicit wording in source material, never inferred capabilities."""

import re

from .core import clean, fold
from .i18n import tr

# A mention can prevent a fuzzy merge. It is not proof of how the system ran.
_TERMS = {
    "remote": r"tele[- ]?oper\w*|remote(?:ly)?[- ]control\w*|control remot[oa]|control a distancia",
    "supervised": r"remote supervision|supervision remota",
    "autonomous": r"autonomous(?:ly)?|autonom[oa]s?|autonomamente",
    "partial": r"partially autonomous(?:ly)?|semi[- ]?autonomous|parcialmente autonom[oa]|semiautonom[oa]",
    "simulation": r"simulations?|simulated|simulators?|simulacion(?:es)?|simulad[oa]s?|simulador",
    "physical": r"physical (?:hardware|robots?|tests?)|real[- ]world|hardware fisico|robots? fisicos?|mundo real",
    "field": r"field (?:tests?|trials?)|in the field|(?:ensayos?|pruebas?) de campo",
    "lab": r"in (?:a |the )?lab(?:oratory)?|en (?:el )?laboratorio",
    "faster": r"faster|mas rapid[oa]s?",
    "slower": r"slower|mas lent[oa]s?",
}
_PATTERNS = {k: re.compile(r"\b(?:" + v + r")\b") for k, v in _TERMS.items()}
_HARDWARE = re.compile(
    r"\b(?:\d+(?:[.,]\d+)?\s*(?:gib|gb|mb)\s*(?:of |de )?(?:vram|ram|gpu memory|memoria)"
    r"|q[2-8](?:_\w+)?|(?:fp|bf|int)(?:4|8|16|32)|\d+[ -]bits?|"
    r"(?:context(?: length| window)?|contexto)(?: de| of|:)? \d[\d,.]*k?(?: tokens)?)\b"
)
_UNCERTAIN = re.compile(
    r"\b(?:not|never|without|no|sin|may|might|could|would|will|plans?|future|"
    r"podria|futuro|planea|previous work|prior work|trabajos previos)\b|n't|\?"
)


def markers(text):
    text = fold(text)
    return frozenset(k for k, pattern in _PATTERNS.items() if pattern.search(text))


def title_terms(title):
    return _PATTERNS["remote"].sub("teleoperation", fold(title))


def qualifiers(title):
    text = fold(title)
    return (
        markers(text),
        re.findall(r"\d+(?:[.,]\d+)*%?", text),
        re.findall(r"(?<=\d)\s*(ms|seconds?|segundos?|s|mb|gb|gib|tb|tokens?)\b", text),
        bool(
            re.search(
                r"\b(?:no|not|never|without|sin|removes?|drops?|ends?|"
                r"disables?|elimina|retira|quita|deja de)\b",
                text,
            )
        ),
    )


def conditions(item):
    """Quote whole short sentences, preserving units and the scope of the claim."""
    robot = re.search(
        r"\b(?:robot\w*|humanoid\w*|drones?)\b", fold(item.title + " " + item.text[:500])
    )
    for sentence in re.split(r"(?<=[.!?])\s+", clean(item.text[:2400])):
        if len(sentence) > 200 or not sentence.endswith((".", "!")):
            continue
        text = fold(sentence)
        if _UNCERTAIN.search(text):
            continue
        hardware = _HARDWARE.search(text)
        modes = markers(text) - {"faster", "slower"}
        if (
            robot
            and result_sentence(sentence)
            and re.search(
                r"\b(?:pruebas? fisicas?|ensayos? fisicos?|on hardware|physical trials?)\b", text
            )
        ):
            return tr("Prueba física", "Hardware test"), sentence
        if robot and modes:
            if re.search(
                r"\b(?:training|trained|adapt|adapting|adapted|adaptation|ajustamos|adaptamos|entren\w*|prior|previous|earlier|antes)\b",
                text,
            ):
                continue
            if not re.search(
                r"\b(?:tested|evaluated|operated|performed|ran|completed|sorted|"
                r"teleoperated|controlled|test|trial|experiment|pruebas?|ensayos?|evaluacion|"
                r"completo|opero|realizo|evaluo|probo|teleoperado|controlo)\b",
                text,
            ):
                continue
            if "partial" in modes:
                modes = modes - {"autonomous"}
            if modes & {"autonomous", "partial"} and not re.search(
                r"\b(?:autonomously|autonomamente|de (?:forma|manera) autonoma|"
                r"(?:fully |partially |semi-)?autonomous (?:operation|mode)|modo autonomo)\b",
                text,
            ):
                continue
            labels = {
                "remote": tr("Teleoperación", "Remote control"),
                "supervised": tr("Supervisión remota", "Remote supervision"),
                "autonomous": tr("Autonomía", "Autonomy"),
                "partial": tr("Autonomía parcial", "Partial autonomy"),
                "simulation": tr("Simulación", "Simulation"),
                "physical": tr("Entorno físico", "Physical setting"),
                "field": tr("Prueba de campo", "Field test"),
                "lab": tr("Laboratorio", "Laboratory"),
            }
            if len(modes) == 1:
                return tr("Según la fuente · ", "Source reports · ") + labels[
                    next(iter(modes))
                ], sentence
            return tr("Condiciones informadas", "Conditions reported"), sentence
        if hardware and re.search(
            r"\b(?:measured|tested|evaluated|benchmarked|ran|throughput|"
            r"medimos|midio|probamos|evaluamos|rendimiento|tokens/s)\b",
            text,
        ):
            return tr("Condiciones informadas", "Conditions reported"), sentence
    return None


def body_terms(text):
    text = fold(text[:1200])
    return markers(text), frozenset(_HARDWARE.findall(text))


def conflicts(left, right):
    """Missing detail alone is not a contradiction between two reports."""
    return any(a and b and a != b for a, b in zip(left, right, strict=True))


def revision_text(value):
    """Ignore minor prose edits only when comparing displayed revisions."""
    value = typography(value)
    # Preserve links, identifiers, signed numbers and command-line options.
    value = re.sub(r"(?<![\w./:-])([a-z]+)[‐‑-]([a-z]+)(?![\w./-])", r"\1 \2", value)
    return re.sub(r"\b(?:has|have)(?= [a-z]+ed\b)", "have", value)


def revision_note(card, previous=None):
    previous = previous or getattr(card, "previous", None)
    if not previous or card.decision.status == "withdrawn":
        return ""
    item = card.decision.primary
    changes = []
    if previous.version and item.version and previous.version != item.version:
        changes.append(clean(previous.version) + " → " + clean(item.version))
    if revision_text(previous.title) != revision_text(item.title):
        changes.append(tr("cambió el título", "title changed"))
    if revision_text(previous.text) != revision_text(item.text):
        changes.append(tr("cambió el texto del canal", "feed text changed"))
    return " · ".join(changes)


def prior_passages(previous, current):
    """Show an attributable textual difference, never a synthesized causal claim."""
    before, after = clean(previous.text), clean(current.text)
    if before == after:
        return []
    a, b = (re.split(r"(?<=[.!?])\s+", text) for text in (before, after))
    for first, second in zip(a, b, strict=False):
        if revision_text(first) != revision_text(second):
            return [tr("Antes · ", "Before · ") + first, tr("Ahora · ", "Now · ") + second]
    if len(b) > len(a):
        return [tr("Texto agregado · ", "Added text · ") + b[len(a)]]
    if len(a) > len(b):
        return [tr("Texto anterior · ", "Earlier text · ") + a[len(b)]]
    return []


def typography(value):
    """Compare common typesetting variants without touching the stored source."""
    import unicodedata

    greek = dict(
        zip(
            "alpha beta gamma delta epsilon eta theta kappa lambda mu omega pi rho tau sigma phi chi psi".split(),
            "αβγδεηθκλμωπρτσφχψ",
            strict=True,
        )
    )
    accents = {"'": "\u0301", '"': "\u0308", "v": "\u030c", "u": "\u0306", "c": "\u0327"}

    def symbol(match):
        name = match[1]
        if name.lower() not in greek:
            return match[0]
        letter = greek[name.lower()]
        return letter.upper() if name[0].isupper() else letter

    value = re.sub(r"\\([a-zA-Z]+) ?", symbol, value)
    value = re.sub(
        r"""\\(['"vuc])\{([A-Za-z])\}|\\(['"])([A-Za-z])""",
        lambda m: (m[2] or m[4]) + accents[m[1] or m[3]],
        value,
    )
    return unicodedata.normalize("NFC", value)


def result_sentence(sentence):
    s = fold(sentence)
    return bool(
        re.search(r"\d+(?:[.,]\d+)?\s*%", s)
        and re.search(
            r"\b(?:accuracy|latency|error rate|pass rates?|success rate|precision|tasa de exito|aciertos|rendimiento|resultados?|pruebas? fisicas?|ensayos? fisicos?)\b",
            s,
        )
        and not _UNCERTAIN.search(s)
        and not re.search(
            r"\b(?:targets?|goal|aims?|objetivo|espera|preve|expected|projected|up to|hasta)\b", s
        )
    )


def _comparative_excerpt(text, passage):
    """Keep both outcome and cost in a verbatim, scoped result."""
    if _UNCERTAIN.search(text) or re.search(
        r"\b(?:prior|previous|projected|predicted|targets?|estimate[ds]?|expected|"
        r"not significant|not statistically significant|inconclusive|failed to|"
        r"hypothetical|proposed goal|if)\b",
        passage,
    ):
        return False
    if re.search(r"[$\\{}]|https?://", text):
        return False
    reference = re.search(
        r"\b(?:over|against|compared (?:with|to)|versus|relative to|than) "
        r"(?:(?:the|a|our|best|strongest|standard|existing|previous|competitive|"
        r"state-of-the-art|strong|prior) ){0,4}baselines?\b",
        text,
    )
    metric = re.search(
        r"\b(?:accuracy|recall|f1|precision|pass rate|success rate|coverage|"
        r"error rate|latency|runtime|training time|memory usage|compute cost|throughput)\b",
        text,
    )
    effect = re.search(
        r"\b(?:cuts?|reduc(?:es?|ed|ing)|improv(?:es?|ed|ing)|increas(?:es?|ed|ing)|"
        r"outperform(?:s|ed)?|lower(?:s|ed)?|achiev(?:es?|ed)|gain|improvement)\b",
        text,
    )
    amount = re.search(
        r"\bby (?:up to |over )?\d+(?:\.\d+)?(?:%| percentage points)|"
        r"\b\d+(?:\.\d+)?% (?:relative )?(?:gain|improvement|lower|higher)\b",
        text,
    )
    scope = re.search(
        r"\b(?:on|across|under|in) [a-z0-9]|\b(?:tests?|trials?|datasets?|benchmarks?)\b", text
    )
    return bool(reference and metric and effect and amount and scope)


def research_quote(d):
    """Allow only a complete, attributable comparison in the selected passage."""
    if d.status != "eligible" or d.primary.kind not in ("journal", "preprint") or not d.passage:
        return None
    for sentence in re.split(r"(?<=[.!?])\s+", d.primary.text):
        if not (55 <= len(sentence) <= 280 and sentence in d.passage and sentence.endswith(".")):
            continue
        s = fold(sentence)
        comparison = re.search(
            r"\bfrom \d+(?:\.\d+)?% to \d+(?:\.\d+)?%|"
            r"\bby \d+(?:\.\d+)?% compared (?:with|to) [a-z0-9]",
            s,
        )
        if not (result_sentence(sentence) and comparison) and not _comparative_excerpt(
            s, fold(d.passage)
        ):
            continue
        if re.search(
            r"\b(?:baseline only|previous|prior|hypothetical|simply assume|not significant)\b|https?://",
            s,
        ):
            continue
        title = clean(d.primary.title)
        return dict(
            title=title,
            headline=title,
            summary=sentence,
            quote_only=True,
            limit=tr(
                "Cita del estudio en inglés. Consultá la evidencia para ver el alcance.",
                "Study excerpt. Check the evidence for scope.",
            ),
            evidence=[title, sentence],
        )
    return None
