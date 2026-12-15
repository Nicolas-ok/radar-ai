"""Reversible, local content-based ranking for otherwise eligible works."""

import re
from collections import Counter

from .core import fold

VERSION = "afinidad-4"
# Match research topics, not publishers, authors or proper names. Each work
# splits one vote across its themes. A repeated mention has no extra weight.
_PATTERNS = {
    "Materiales": r"materials? (?:design|discovery|optimization)|crystall?\w*|steels?|alloys?|composites?|materiales|aceros?|aleaciones?|cristal\w*",
    "Robótica": r"robot\w*|humanoids?|humanoides?|cobots?|visuomotor|grasping|manipulacion robotica",
    "Conducción autónoma": r"autonomous vehicles?|robotaxis?|coches? autonomos?|autonomous driv\w*|self.driving|driving polic\w*|conduccion autonoma|vehiculos? autonomos?",
    "Energía eólica": r"wind (?:power|energy|turbines?|farms?)|eolic\w+",
    "Energía solar": r"solar (?:energy|power|cells?|panels?)|energia solar|fotovoltaic\w*",
    "Agentes y automatización": r"agents? (?:make|build|write|run|for coding)|agentes? de inteligencia artificial|coding assistants?|(?:ai|data|llm|software|coding|autonomous) agents?|agentic (?:workflows?|systems?)|agentes? (?:de (?:ia|datos)|autonomos?)",
    "Interacción entre agentes": r"multi.agent|collusion|collud\w*|cartels?|multiagente\w*|colusion|cooperacion entre agentes",
    "Eficiencia de cómputo": r"consumo de (?:agua|energia) por consulta|(?:energia|agua|electricidad).{0,40}(?:consulta|inferencia)|energy per query|inference latency|inference of (?:llms|large language models)|tool calls|inference cost|training cost|compute cost|peak memory|memory usage|cost[eo] de (?:inferencia|entrenamiento)|llamadas a herramientas|consumo de memoria",
    "Aprendizaje por refuerzo": r"reinforcement learning|aprendizaje por refuerzo",
    "Seguridad y control": r"safe reinforcement learning|safety constraints?|ai safety|alignment|alineamiento|seguridad de la ia",
    "Medicina": r"clinical|patients?|diagnos\w+|healthcare|medical|hospital\w*|pacientes?|medicin\w*|clinic\w*",
    "Biología y química": r"cellular dynamics|cell fate|embryos?|proteins?|molecul\w*|enzymes?|genom\w+|proteinas?|enzimas?|quimica",
    "Clima": r"climate|weather forecast\w*|rainfall|drought|clima\w*|sequia\w*|pronostico meteorologico",
    "Razonamiento": r"reasoning|logical inference|razonamiento|inferencia logica",
    "Matemáticas": r"theorems?|conjectures?|mathematic\w+|teoremas?|conjeturas?|matematic\w+",
    "Privacidad": r"privacy|privacidad|private data|datos privados",
    "Ciencias de la Tierra": r"geolog\w+|sedimentolog\w+|seismic|sismic\w*",
    "Programación": r"software engineering|code generation|code repair|debugging|programacion|generacion de codigo",
    "Lenguaje y voz": r"named entity recognition|speech recognition|translation|transcription|reconocimiento de voz|traduccion|transcripcion",
    "Visión": r"computer vision|pose estimation|ai.generated videos?|image (?:classification|recognition|generation)|vision (?:artificial|por computadora)|generacion de imagenes",
}
_TOPICS = {label: re.compile(r"\b(?:" + pattern + r")\b") for label, pattern in _PATTERNS.items()}


def title_topics(item):
    title = fold(item.title)
    labels = [name for name, pattern in _TOPICS.items() if pattern.search(title)]
    if item.kind == "news":
        if (
            re.search(r"\b(?:agents?|agentic|automation|tool calling|automate\w*)\b", title)
            and "Agentes y automatización" not in labels
        ):
            labels.append("Agentes y automatización")
        if not labels and re.search(
            r"\b(?:cli|developer\w*|coding|open.source|code|compiler|workbench|self.hosted|linter|local ai|github|sdk|debug\w*|tooling|terminal|api)\b",
            title,
        ):
            labels.append("Programación")
    return labels


def topics(item):
    # Prefer the subject of the work to incidental mentions in the introduction.
    labels = title_topics(item)
    body = fold(item.text)
    if not labels:
        labels = [name for name, pattern in _TOPICS.items() if pattern.search(body[:550])]
    efficiency = "Eficiencia de cómputo"
    if efficiency not in labels and _TOPICS[efficiency].search(body):
        for sentence in re.split(r"(?<=[.!?])\s+", body):
            if (
                _TOPICS[efficiency].search(sentence)
                and re.search(r"\d", sentence)
                and re.search(
                    r"\b(?:cut\w*|reduc\w*|lower\w*|dropped|fell|bajo|ahorr\w*)\b", sentence
                )
                and not re.search(r"\b(?:not|no|could|may|might|podria)\b", sentence)
            ):
                labels.append(efficiency)
                break
    return tuple(labels)


class Preferences:
    def __init__(self, examples):
        self.positive = Counter()
        self.negative = Counter()
        self.voted = {}
        for key, vote, item in examples:
            labels = topics(item)
            if not labels:
                continue
            self.voted[key] = (vote, labels)
            bucket = self.positive if vote > 0 else self.negative
            for label in labels:
                bucket[label] += 1 / len(labels)

    def strength(self, label, exclude=None):
        pos, neg = self.positive[label], self.negative[label]
        previous = self.voted.get(exclude)
        if previous and label in previous[1]:
            weight = 1 / len(previous[1])
            if previous[0] > 0:
                pos -= weight
            else:
                neg -= weight
        return 4 * (pos - neg) / (2 + pos + neg)

    def adjust(self, card):
        labels = topics(card.decision.primary)
        effects = {label: round(self.strength(label, card.key), 3) for label in labels}
        return round(sum(effects.values()) / max(1, len(labels)), 3), [
            k for k, v in effects.items() if v
        ]

    def scores(self):
        return sorted(
            (
                (label, self.strength(label))
                for label in self.positive.keys() | self.negative.keys()
            ),
            key=lambda pair: (-pair[1], pair[0]),
        )


def curate(scores, labels, places, familiar, discoveries, fixed=(), protected=()):
    """Reordenar solo cupos libres. Los índices remiten al orden de mérito."""
    pending = list(range(len(scores)))
    chosen = []
    represented = set(fixed)
    for slot in range(len(fixed), len(fixed) + min(places, len(scores))):
        first = pending[0]
        pick = first
        if slot >= 3 and labels[first] and labels[first] in represented:
            for i in pending[1:]:
                if scores[first] - scores[i] > 1:
                    break
                if labels[i] and labels[i] not in represented and i not in protected:
                    pick = i
                    break
        if (
            slot == len(fixed) + places - 1
            and slot >= 3
            and pick == first
            and labels[first]
            and labels[first] in represented
        ):
            pick = next(
                (
                    i
                    for i in pending
                    if i in discoveries
                    and labels[i]
                    and labels[i] not in familiar
                    and labels[i] not in represented
                    and scores[first] - scores[i] <= 2
                ),
                first,
            )
        pending.remove(pick)
        chosen.append(pick)
        represented.add(labels[pick])
    return chosen + pending
