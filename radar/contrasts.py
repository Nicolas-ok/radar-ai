"""Bind a reported improvement to its test population and its counterevidence."""

import re

from .i18n import tr

_NUMBER = r"(\d+(?:\.\d+)?)"
_SCORE = re.compile(
    r"\b(benchmark|validation|training|development)(?: set)? accuracy "
    r"(?:rises?|rose|increases?|increased|improves?|improved|went|goes) from "
    + _NUMBER
    + r"% to "
    + _NUMBER
    + r"%",
    re.I,
)
_TEST = r"(?:independent|unseen|external|held[- ]out|separate)"
_CHANCE = re.compile(
    rf"^(?:the )?(?:{_TEST} (?:test )?accuracy|accuracy on (?:an? |the )?{_TEST} (?:test )?(?:set|data)) "
    r"(?:stays?|stayed|remains?|remained|was|is) (?:at|near|close to) chance(?: level)?[.!]?$",
    re.I,
)
_CAVEAT = re.compile(
    rf"\b(?:{_TEST} (?:test|data|evaluation)|test accuracy|however|but|in contrast|yet|gains?|improvements?)\b"
    r"[^.!?]{0,145}\b(?:chance|disappear\w*|vanish\w*|revers\w*|decreas\w*|fell|worse|did not|does not|no (?:gain|improvement)|not significant|unchanged)\b",
    re.I,
)


def qualify(d):
    """Return None when ordinary rendering applies. Abstain on unresolved conflicts."""
    sentences = re.split(r"(?<=[.!?])\s+", d.primary.text.strip())
    for i, line in enumerate(sentences):
        if line not in d.passage or "%" not in line:
            continue
        after = sentences[i + 1 : i + 3]
        match = _SCORE.search(line)
        if (
            match
            and after
            and _CHANCE.fullmatch(after[0])
            and 0 <= float(match[2]) < float(match[3]) <= 100
            and not re.search(
                r"\b(?:not|if|would|may|could|hypothetical|only if|unless)\b", line, re.I
            )
        ):
            _, low, high = match.groups()
            title = tr(
                "La IA mejoró su nota, pero en otra prueba quedó cerca del azar",
                "AI scored higher on one test but was close to guessing on another",
            )
            random_labels = re.search(
                r"\b(?:random labels|randomly assigned labels|randomized labels)\b", line, re.I
            )
            return dict(
                title=title,
                short=title,
                specific=True,
                extractive=True,
                summary=tr(
                    f"Los aciertos pasaron del {low.replace('.', ',')}% al {high.replace('.', ',')}% en la primera evaluación. En otra prueba, el resultado siguió cerca del azar.",
                    ("The correct answers were assigned at random. " if random_labels else "")
                    + f"Accuracy rose from {low}% to {high}% on the first test. On new examples, it stayed close to chance.",
                ),
                context=tr(
                    "Una mejor nota en una prueba no garantiza que el sistema resuelva casos nuevos.",
                    "A higher score on one test does not guarantee better answers on new examples.",
                ),
                use=tr(
                    "Para elegir un modelo, conviene reservar ejemplos que no intervengan en la selección.",
                    "When choosing a model, set aside examples that play no part in selection.",
                ),
                limit=tr(
                    "En esta tarea se asignaron las respuestas correctas al azar. La prueba muestra cómo puede engañar una mejora en el puntaje.",
                    "This experiment shows how a score can rise even when there is no pattern to learn.",
                )
                if random_labels
                else tr(
                    "La diferencia se observó en esta tarea. No indica qué pasará en otras.",
                    "The gap was observed on this task and may differ on others.",
                ),
                evidence=[d.primary.title, line, after[0]],
            )
        if _CAVEAT.search(line) or any(_CAVEAT.search(s) or _CHANCE.fullmatch(s) for s in after):
            return dict(
                uncertain=True,
                extractive=True,
                title=tr("Comparación en revisión", "Comparison under review"),
                summary=tr(
                    "El estudio incluye un contraste que requiere revisión.",
                    "The study reports a contrast that needs review.",
                ),
                evidence=[d.primary.title, line, *after],
            )
    return None


# Two outcomes must share one baseline and scope. "x" is a ratio, not a percent.
_PHASES = {
    "training": ("entrenamiento", "training"),
    "inference": ("procesamiento", "inference"),
    "discovery": ("búsqueda", "search"),
    "search": ("búsqueda", "search"),
    "evaluation": ("evaluación", "evaluation"),
}
_JOINT = re.compile(
    r"^On ([\w.-]+), [\w .-]{1,60} (?:achieves?|achieved|yielded|shows?|showed) an? (?:mean |average )?accuracy improvement of "
    + _NUMBER
    + r"% (?:over|compared with) ([\w .-]{1,60}?) (?:with|and) an? "
    + _NUMBER
    + r"[x×] reduction in ("
    + "|".join(_PHASES)
    + r") time\.?$",
    re.I,
)


def paired(d):
    for line in re.split(r"(?<=[.!?])\s+", d.primary.text):
        if line not in d.passage or not (m := _JOINT.fullmatch(line)):
            continue
        scope, accuracy, reference, ratio, phase = m.groups()
        if not (0 < float(accuracy) and 1 < float(ratio)) or re.search(
            r"\b(?:not|no|never|may|could|would|if|up to|at most)\b", line, re.I
        ):
            continue
        es, en = _PHASES[phase.lower()]
        title = tr(
            f"Más aciertos y menos tiempo de {es} en la misma prueba",
            f"Accuracy improved and {en} took less time in the same test",
        )
        # Only name the search target if the source identifies it.
        variants = None
        if phase.lower() in {"discovery", "search"}:
            variants = next(
                (
                    s
                    for s in [d.primary.title, *re.split(r"(?<=[.!?])\s+", d.primary.text)]
                    if re.search(
                        r"\b(?:speciali[sz]ed|task-specific|specialist) (?:variants|models)\b",
                        s,
                        re.I,
                    )
                ),
                None,
            )
        if variants:
            title = tr(
                "Encontraron modelos especializados en menos tiempo y con más aciertos",
                "A faster search found more accurate AI models for specific tasks",
            )
        return dict(
            title=title,
            short=title,
            specific=True,
            extractive=True,
            summary=tr(
                f"Frente a {reference}, la precisión mejoró un {accuracy.replace('.', ',')}%. El tiempo de {es} se dividió por {ratio.replace('.', ',')}.",
                f"The new method cut search time by a factor of {ratio}. The models it found were {accuracy}% more accurate than those found with {reference}."
                if variants
                else f"Compared with {reference}, accuracy improved by {accuracy}%. Time spent on {en} fell by a factor of {ratio}.",
            ),
            context=tr(
                "Adaptar una IA a una tarea puede exigir probar muchas versiones. El equipo midió cuánto tardó en buscar una y cuántas veces acertó.",
                "Adapting AI to a task can require testing many versions. The team measured both search time and accuracy.",
            )
            if variants
            else tr(
                "Ahorrar tiempo puede tener un costo en aciertos. En esta comparación mejoraron ambas medidas.",
                "Saving time can cost accuracy. Here both measures improved.",
            ),
            use=tr(
                "Podría servir para elegir qué versión de un modelo probar primero en una tarea nueva.",
                "This could help choose which version of a model to try first on a new task.",
            )
            if variants
            else tr(
                f"Podría ayudar a comparar métodos cuando hay poco tiempo para la etapa de {es}.",
                f"This could help choose a method when time for {en} is limited.",
            ),
            limit=tr(
                f"Las cifras corresponden a {scope}. El tiempo se midió para esa etapa, no para el proceso completo.",
                f"The team tested {scope}. It timed the search, not how quickly the model answers."
                if variants
                else f"These figures apply to {scope}. The time measurement covers just that step, not the whole process.",
            ),
            evidence=list(
                dict.fromkeys([d.primary.title, line] + ([variants] if variants else []))
            ),
        )
    return None
