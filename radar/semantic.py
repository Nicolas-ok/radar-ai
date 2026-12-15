"""Opt-in local task retrieval. Never modifies scientific decisions or ranks."""

import json
import re
import subprocess
from pathlib import Path

from .meaning import BACKGROUND, FOCUS, PATTERNS, TASKS, resolve

ROOT = Path.home() / ".local/share/radar/minilm-v1"
MINIMUM = 0.50
MARGIN = 0.05


def infer(texts):
    if not texts:
        return []
    try:
        proc = subprocess.run(
            [str(ROOT / "env/bin/python"), "-I", str(Path(__file__).with_name("_minilm.py"))],
            input=json.dumps(texts),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=True,
        )
        results = json.loads(proc.stdout)
        if isinstance(results, list) and len(results) == len(texts):
            return results
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return [None] * len(texts)


def accept(row):
    if not isinstance(row, (tuple, list)) or len(row) != 3:
        return None
    key, first, second = row
    if (
        isinstance(key, str)
        and key in TASKS
        and type(first) in (float, int)
        and type(second) in (float, int)
        and MINIMUM <= first <= 1
        and -1 <= second <= first - MARGIN
    ):
        return key
    return None


def candidate(d):
    from .castellano import brief

    if d.status not in ("eligible", "follow") or (d.status == "eligible" and d.score <= 0):
        return False
    s = brief(d)
    if not s or s.get("task") or s.get("purpose_only"):
        return False
    if s.get("use") and not s.get("family"):
        return False
    p = d.primary
    text = p.title + ". " + p.text[:480]
    if resolve(p, d.passage) or resolve(p, ""):
        return False
    if sum(bool(pattern.search(text)) for pattern in PATTERNS.values()) > 1:
        return False
    return not re.search(
        r"\b(?:we do not|unrelated|auxiliary|rather than|outside the scope|prior work|not (?:study|evaluate|test))\b",
        text + " " + d.passage,
        re.I,
    ) and not re.search(
        r"\b(?:evaluation of|evaluating|benchmarking|survey of|bias in|detection of)\b",
        p.title,
        re.I,
    )


# A related subject alone (e.g. an image) does not establish a task.
ANCHORS = {
    "source": r"authorship|attribut\w* (?:the )?(?:text|source)|source model",
    "speech": r"transcri\w*|dictation|speech recogn\w*|speech.to.text|asr",
    "translation": r"translat\w*|locali[sz]ation",
    "repair": r"repair\w*|bug fix\w*|fix\w* (?:software|bugs?)|issue resolution",
    "retrieval": r"retriev\w*|document search",
    "objects": r"detect\w*|object locali[sz]ation",
    "review": r"peer review\w*|review\w* (?:papers|manuscripts)",
    "forecast": r"forecast\w*|predict\w* (?:future|time.series)",
    "design": r"text.to.image|generat\w* (?:an? |new )?images?|image synthesis",
    "maintenance": r"maintenance|failure prediction",
    "navigation": r"navigat\w*|browser (?:agents?|automation)|web (?:agents?|tasks?)",
    "compact": r"(?:model|network|dnn|llm) compression|compress\w* (?:\w+ ){0,3}(?:models?|networks?)|weight quantization",
    "edit": r"edit\w*|refactor\w*",
    "training": r"efficient training|training (?:cost|efficiency|time)|accelerat\w* training",
    "long": r"long.context|long documents?",
    "3d": r"3d (?:objects?|shapes?|assets?)|mesh generation",
    "video": r"text.to.video|video generat\w*|generat\w* videos?|video synthesis",
    "sound": r"tts|speech synthesis|text.to.speech|synthesi[sz]\w* speech",
    "reason": r"math\w* (?:reasoning|problem\w*)|solv\w* (?:math\w*|equations?)",
    "manipulate": r"manipulat\w*|grasp\w*|pick.and.place",
    "classification": r"classif\w*",
}


def anchor(item, key):
    for part in [item.title, *re.split(r"(?<=[.!?])\s+", item.text[:480])]:
        if part != item.title and (
            not FOCUS.search(part) or BACKGROUND.search(part) or not part.endswith((".", "!", "?"))
        ):
            continue
        if re.search(r"\b(?:" + ANCHORS[key] + r")\b", part, re.I):
            return part


def retrieve(decisions):
    eligible = [d for d in decisions if candidate(d)]
    texts = [d.primary.title + ". " + d.primary.text[:480] for d in eligible]
    matches = {}
    for d, row in zip(eligible, infer(texts) if texts else [], strict=True):
        key = accept(row)
        if key and anchor(d.primary, key):
            matches[d] = key
    return matches


def enrich(info, key, item):
    # A semantic match is a reading aid, not a verified interpretation of the figure.
    from .english import local_task

    task = local_task(key, TASKS[key])
    return dict(
        info,
        semantic=key,
        evidence=list(dict.fromkeys([*info["evidence"], anchor(item, key)])),
        semantic_action=task.action,
        semantic_context=task.consequence,
        semantic_use=task.application,
    )
