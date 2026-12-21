"""Bilingual readings of bounded comparisons in eligible research passages."""

import re

from .conditions import _UNCERTAIN
from .core import fold
from .evidence import research_card
from .i18n import number, tr
from .tradeoffs import tradeoff

_NUMBER = r"(?:0|[1-9]\d*)(?:\.\d+)?"
_TIME = re.compile(
    rf"\breduce[sd] (?:the )?(?:overall )?(?:model )?deployment time by up to ({_NUMBER})% "
    r"compared (?:with|to) manual deployment, (?:with|(?:meanwhile )?achieving) "
    rf"(over |more than )?({_NUMBER})% (?:shorter|lower) inference latency on average\.$"
)
_SPLIT = re.compile(
    r"\bwith ([1-9]\d*)-entry lists, (?:the |our )?\w+ reduce[sd] word error rate (?:\(wer\) )?"
    rf"by ({_NUMBER})% on (\w+) public test sets(?:, with {_NUMBER}% fewer entity-word errors,)? "
    rf"and by ({_NUMBER})% on (?:private|non-public) test sets( with each user's contact list)?, "
    r"(?:all )?relative to non-biasing baselines\.$"
)
_TRANSFER = re.compile(
    r"\b(?:fails? to (?:transfer|generalize)(?: reliably)? across two (?:held-out|unseen) products"
    r"|on two (?:held-out|unseen) products, the simulator fails? to (?:transfer|generalize)), "
    rf"(?:producing|with) errors approximately ({_NUMBER})x and ({_NUMBER})x "
    r"those of their respective best (non-llm )?baselines\.$"
)
_COUNTS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def _percentages(a, b):
    return all(0 < float(x) <= 100 for x in (a, b))


def _reading(text, passage):
    if m := _TIME.search(text):
        peak, bound, mean = m.groups()
        if not _percentages(peak, mean) or (bound and float(mean) >= 100):
            return None
        a, b = number(peak), number(mean)
        more = tr("más de ", "over ") if bound else ""
        return (
            tr("Menos tiempo para desplegar modelos", "Shorter model deployment time"),
            tr(
                f"Frente al despliegue manual, el tiempo de despliegue bajó hasta {a}%. La latencia de inferencia bajó {more}{b}% en promedio.",
                f"Compared with manual deployment, deployment time fell by up to {a}%. Inference latency fell by {more}{b}% on average.",
            ),
            tr(
                "Preparar un modelo y obtener una respuesta son dos esperas distintas.",
                "Deploying a model and waiting for a response are separate costs.",
            ),
            tr(
                "Medí por separado cuánto tarda la instalación y cuánto tarda cada consulta.",
                "Measure setup and per-query time separately.",
            ),
            tr(
                "El ahorro en despliegue es un máximo. El promedio corresponde solo a la latencia.",
                "The deployment saving is a maximum. Only latency is averaged.",
            ),
        )
    if m := _SPLIT.search(text):
        size, public, count, private, contacts = m.groups()
        scope = tr(" con listas de contactos", " with contact lists") if contacts else ""
        if count in _COUNTS:
            count = str(_COUNTS.index(count))
        if not re.fullmatch(r"[1-9]\d*", count) or not _percentages(public, private):
            return None
        a, b = number(public), number(private)
        return (
            tr(
                "Reconocimiento de voz con listas de palabras", "Speech recognition with word lists"
            ),
            tr(
                f"Con listas de {size} entradas, la tasa de error por palabra bajó {a}% en {count} conjuntos públicos y {b}% en pruebas privadas{scope} frente a sistemas sin priorización.",
                f"With {size}-entry lists, word error rate fell by {a}% on {count} public datasets and {b}% on private tests{scope} versus non-biasing baselines.",
            ),
            tr(
                "La reducción del error cambia según los datos de prueba.",
                "Error reduction varies with the test data.",
            ),
            tr(
                "Probá el reconocimiento con el vocabulario de tus usuarios.",
                "Test recognition with your users’ vocabulary.",
            ),
            tr(
                "Los porcentajes son relativos. La prueba privada no representa al conjunto público.",
                "These are relative changes. Private results do not describe the public datasets.",
            ),
        )
    if m := _TRANSFER.search(text):
        first, second, non_llm = m.groups()
        if min(float(first), float(second)) <= 1:
            return None
        a, b = number(first), number(second)
        reference = (
            tr(" sin modelos grandes de lenguaje", " without large language models")
            if non_llm
            else ""
        )
        return (
            tr(
                "El simulador pierde precisión en dos productos",
                "Simulator falls short on two unseen products",
            )
            if re.search(r"\bthe simulator\b", passage)
            else tr(
                "Más error que las referencias en dos productos",
                "Higher errors than baselines on two products",
            ),
            tr(
                f"En dos productos reservados para la prueba, los errores fueron aproximadamente {a} y {b} veces los de la mejor referencia{reference} de cada producto.",
                f"On two held-out products, errors were approximately {a} and {b} times those of each product’s best baseline{reference}.",
            ),
            tr(
                "Acertar en un producto no garantiza que el método funcione en otro.",
                "Performance on one product may not carry over to another.",
            ),
            tr(
                "Validá el método en cada producto antes de extrapolar resultados.",
                "Validate on each product before extrapolating.",
            ),
            tr(
                "Cada factor compara con una referencia distinta. La comparación abarca dos productos nuevos.",
                "Each factor uses a different baseline. This comparison covers two unseen products.",
            ),
        )
    return None


def measured_result(d):
    if d.status != "eligible" or d.primary.kind not in {"journal", "preprint"} or not d.passage:
        return None
    passage = fold(d.passage)
    # An independent ablation without the input does not negate the main test.
    if _UNCERTAIN.search(re.sub(r"\bwithout (?:a |the )?lists?\b", "", passage)) or re.search(
        r"\b(?:prior|previous|expected|hypothe\w*|forecast\w*|predicts?|projected|estimate[ds]?|aims?|targets?|insignificant|assume[ds]?|if)\b",
        passage,
    ):
        return None
    for sentence in re.split(r"(?<=[.!?])\s+", d.primary.text):
        if (
            len(sentence) > 360
            or sentence not in d.passage
            or _UNCERTAIN.search(fold(sentence))
            or "://" in sentence
        ):
            continue
        result = tradeoff(sentence, passage) or _reading(fold(sentence), passage)
        if result:
            return research_card(d, [sentence], *result)
    return None
