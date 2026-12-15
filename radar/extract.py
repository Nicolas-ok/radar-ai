"""Extract English copy from contiguous spans without assuming a subject vocabulary."""

import re
from collections import Counter
from dataclasses import dataclass
from math import log

# Bound the work per item. Offsets refer to the stored plain text, not the raw HTML.
_BOUNDARY = re.compile(r"""[.!?][”’"']?(?=\s|$)""")
_ABBREV = re.compile(
    r"(?:\b(?:Mr|Ms|Dr|Prof|Inc|Ltd|No|Fig|e\.g|i\.e)|(?:\b[A-Za-z]\.)+[A-Za-z]|\b[A-Z])\.$"
)
_REFERENCE = re.compile(
    r"^(?:It|They|Its|Their|These|This|That|Those|He|She|But|However|Instead|And|So|For example|As a result|In contrast|In other words|Such|Here|There)\b",
    re.I,
)
_JUNK = re.compile(
    r"(^|\s)(?:https?://|www\.|[{}<>]|\w+@\w+)|appeared first on|\b(?:subscribe|newsletter|cookie policy|sponsored|all rights reserved|read more|click here|sign up|photo by|(?:photo |image )?credit(?=:)|image credit|the post .+ appeared)\b",
    re.I,
)
_BOUND = re.compile(
    r"\b(?:only|except|unless|however|limited|limitation\w*|but|although|yet|restricted|require[sd]?|preview|paid|prerequisite\w*|beta|not|never|cannot|until|subject to|pending|still|suspended|withdrawn|paused|retract\w*)\b|n['’]t\b",
    re.I,
)
_REVERSAL = re.compile(
    r"\b(?:retract\w*|withdrawn|suspended|postponed|cancelled|canceled|paused|correction|discontinued|reversed)\b",
    re.I,
)
_PREAMBLE = re.compile(
    r"^(?:Welcome|Hello|Hi |We(?:’re|'re| are) (?:excited|happy|thrilled|pleased)|In this (?:post|article|blog|tutorial)|Read |Learn |See |Discover |Last (?:week|month)|Imagine |Picture |If |I |Let['’]s)",
    re.I,
)
_STOP = set(
    "the with and that this than have has for from who how you our are will can its into their they new when what about now your these was more first not only why all also some but most here just one other over which there been people used today would make using".split()
)


def terms(text):
    return set(re.findall(r"[^\W_]{3,}", text.casefold())) - _STOP


@dataclass(frozen=True)
class Span:
    text: str
    offset: int


def spans(text):
    start = 0
    found = []
    for m in _BOUNDARY.finditer(text, 0, min(6000, len(text))):
        if m.end() < len(text) and not text[m.end()].isspace():
            continue
        line = text[start : m.end()].lstrip()
        if _ABBREV.search(line):
            continue
        found.append(Span(line, m.end() - len(line)))
        start = m.end()
        if len(found) == 24:
            break
    return found


def usable(s, minimum=30):
    return (
        minimum <= len(s) <= 360
        and s.endswith((".", ".”", '."'))
        and not s.endswith("...")
        and not _JUNK.search(s)
        and len(s.split()) >= 5
        and s.count("(") == s.count(")")
        and s.count('"') % 2 == 0
    )


def _quality(sentence, anchors, frequency, count, index):
    keys = terms(sentence)
    matched = keys & anchors
    # Title words repeated throughout an article are less discriminating.
    affinity = sum(1 + log((count + 1) / (frequency[t] + 1)) for t in matched)
    words = sentence.split()
    dense = sum(len(w) > 13 or w.isupper() and len(w) > 2 for w in words)
    return (
        min(5, affinity)
        + 3 / (1 + index)
        - abs(len(words) - 17) / 10
        - min(dense, 4) * 0.5
        - 4 * bool(_PREAMBLE.search(sentence))
        - 3 * bool(_REFERENCE.search(sentence))
        - 4 * bool(keys == anchors)
    )


def _continues(left, right):
    """Prefer connected sentences to adjacency alone."""
    return bool(_REFERENCE.search(right) or _BOUND.search(right) or terms(left) & terms(right))


def context_window(item, info):
    """Keep the chosen fact. Expand a single literal span only where it needs context."""
    current = info["summary"]
    if current not in info["evidence"] or not usable(current):
        return
    lines = spans(item.text)
    idx = next((i for i, s in enumerate(lines) if s.text == current), None)
    if idx is None or len(current) >= 280 or _REVERSAL.search(item.text[:1200]):
        return
    anchors = terms(info["title"])
    keys = terms(current)
    if not anchors or not keys:
        return

    def join(a, b):
        pair = item.text[a.offset : b.offset + len(b.text)]
        if len(pair) <= 320 and usable(pair):
            info.update(summary=pair, evidence=[item.title, pair])

    # A definite subject or a demonstrative can refer back to an unnamed
    # discovery. A preceding sentence can also carry scope missing in the lead.
    if idx:
        previous = lines[idx - 1]
        before = previous.text
        missing = terms(before) - keys
        reference = _REFERENCE.search(current) or re.search(r"\b(?:these|those)\b", current, re.I)
        definite = (
            current.startswith("The ")
            and not terms(current.split()[1]) & anchors
            and not current.split()[1][0].isupper()
        )
        scoped = _qualification(before) and len(terms(before) & anchors) >= 2
        if (
            usable(before)
            and not _REFERENCE.search(before)
            and not re.search(r"\b(?:these|those|their|them|its)\b", before, re.I)
            and not re.match(r"It (?:took|takes|seems) ", current)
            and not _PREAMBLE.search(before)
            and len(missing) >= 3
            and (reference or definite or scoped)
            and not (
                definite
                and len(keys & anchors) >= 3
                and not scoped
                and not re.search(r"\b(?:could|may|might)\b", current)
            )
            and (
                terms(before) & (anchors | keys)
                or (idx == 1 and (reference or re.search(r"\b(?:could|may|might)\b", current)))
            )
        ):
            join(previous, lines[idx])
            if info["summary"] != current:
                return

    # Expand a headline echo or keep a linked measurement with its subject.
    if idx + 1 >= len(lines):
        return
    following = lines[idx + 1]
    detail = following.text
    # An ad embedded in an article can have internally consistent numbers
    # yet share no specific subject with the headline.
    # A recurring series label before a colon is insufficient evidence.
    subject = terms(info["title"].split(": ", 1)[-1])
    shared = (keys | terms(detail)) & subject
    if len(shared) < 2:
        return
    if re.search(r"\b(?:[Ww]e|[Oo]ur|us|I|[Mm]y)\b", detail):
        return
    linked = terms(detail) & keys
    echo = len(keys - anchors) <= max(3, len(keys) // 3)
    measured = (
        bool(re.search(r"(?<![\w.])(?!(?:19|20)\d{2}\b)\d+(?:[.,]\d+)?(?:%|\b)", detail))
        and (len(linked) >= 2 or linked & anchors or _REFERENCE.search(detail))
        and not re.search(r"\d", current)
    )
    if (
        (echo or measured)
        and usable(detail)
        and _continues(current, detail)
        and not _PREAMBLE.search(detail)
        and len(terms(detail) - (keys | anchors)) >= 3
        and not detail.startswith(('"', "“"))
    ):
        join(lines[idx], following)


def select(title, text):
    lines = spans(text)
    anchors = terms(title)
    freq = Counter(t for line in lines for t in terms(line.text))
    candidates = []
    for i, line in enumerate(lines):
        s = line.text
        if not usable(s):
            continue
        if i and _REFERENCE.search(s):
            continue
        if i > 1 and not terms(s) & anchors:
            continue
        if i and _BOUND.search(lines[i - 1].text) and not _JUNK.search(lines[i - 1].text):
            continue
        value = _quality(s, anchors, freq, len(lines), i)
        end = line.offset + len(s)
        if i + 1 < len(lines):
            following = lines[i + 1]
            adjacent = text[line.offset : following.offset + len(following.text)]
            needed = _qualification(following.text)
            if needed and (len(adjacent) > 430 or not usable(following.text)):
                continue
            if needed or (
                len(adjacent) <= 260
                and usable(following.text)
                and (
                    _REFERENCE.search(following.text)
                    or (
                        len(s) < 68
                        and (
                            not (terms(s) & anchors) - {"every", "each", "any"}
                            or _continues(s, following.text)
                        )
                    )
                )
            ):
                end = following.offset + len(following.text)
        candidates.append((value, -i, text[line.offset : end]))
    return max(candidates, default=(0, 0, ""))[2]


def _qualification(s):
    return bool(
        _BOUND.search(s)
        and not _JUNK.search(s)
        and (
            re.match(
                r"^(?:But|Yet|However|Although|Except|Only|For now|So far|It |This |These |They )",
                s,
            )
            or _REVERSAL.search(s)
        )
    )


def refine(item, info):
    """Only replace a weak lead. An isolated pronoun cannot identify the actor."""
    current = info["summary"]
    lines = spans(item.text)
    if not lines or current.endswith("?"):
        return
    if _REFERENCE.search(current):
        for prev, line in zip(lines, lines[1:], strict=False):
            if not current.startswith(line.text):
                continue
            paired = item.text[prev.offset : line.offset + len(current)]
            if (
                paired.endswith(current)
                and len(paired) <= 320
                and usable(prev.text)
                and terms(prev.text) & terms(item.title)
                and not _REFERENCE.search(prev.text)
                and not _PREAMBLE.search(prev.text)
            ):
                info.update(summary=paired, evidence=[item.title, paired])
                return
    needs_context = (
        _JUNK.search(current)
        or _PREAMBLE.search(current)
        or _REFERENCE.search(current)
        or len(current) > 225
        or not terms(item.title) & terms(current)
        or not usable(current)
        or current == item.text
    )
    if not needs_context:
        return
    chosen = select(item.title, item.text)
    if not chosen or chosen == current or _PREAMBLE.search(chosen) or _REFERENCE.search(chosen):
        return
    if current.endswith(chosen) and current in item.text:
        prefix = current.removesuffix(chosen).strip()
        # A caption or a redundant preface can be removed, but never a scope
        # condition, an attribution required by the title or a measurement.
        if (
            not _BOUND.search(prefix)
            and not re.search(r"\d", prefix)
            and not (names(prefix) & names(item.title)) - names(chosen)
            and (_JUNK.search(prefix) or not terms(prefix) & (terms(item.title) - terms(chosen)))
            and len(terms(chosen) & terms(item.title)) >= 2
        ):
            info.update(summary=chosen, evidence=[item.title, chosen])
            return
    if current in item.text and current not in chosen:
        if (len(current) > 225 and len(chosen) > len(current) - 35) or re.search(
            r"\b(?:any such|these|those|they|their|them)\b", chosen.split(". ")[0], re.I
        ):
            return
        if re.search(
            r"\b(?:today|now|currently|announc\w*|releas\w*)\b", current, re.I
        ) and not _JUNK.search(current):
            return
        if (names(current) & names(item.title)) - names(chosen):
            return
        if len(terms(current) & terms(item.title)) > len(terms(chosen) & terms(item.title)):
            return
        if _REVERSAL.search(item.text[:1200]):
            return
        if not _JUNK.search(current) and (_BOUND.search(current) or re.search(r"\d", current)):
            return
    if not (terms(item.title) & terms(chosen)) and current != item.text:
        return
    info.update(summary=chosen, evidence=[item.title, chosen])


def guard(item, info):
    """Keep an adjacent qualification, with its source span, as a reading limit."""
    for quote in tuple(info["evidence"][1:]):
        start = item.text.find(quote)
        if start < 0 or not quote.endswith("."):
            continue
        following = spans(item.text[start + len(quote) :].lstrip())
        if following:
            caveat = following[0].text
            if (
                _qualification(caveat)
                and (
                    _REVERSAL.search(caveat)
                    or re.search(
                        r"\b(?:only|except|unless|limited|limitation\w*|restricted|require[sd]?|preview|paid|beta|cannot|until|pending)\b",
                        caveat,
                        re.I,
                    )
                )
                and caveat not in info["summary"]
                and caveat not in info["evidence"]
                and len(caveat) <= 360
            ):
                info["limit"] = caveat
                info["evidence"].append(caveat)
                break
    info["summary"] = re.sub(r"(?<=\w) +([.,;:!?])(?=\s|$)", r"\1", info["summary"])
    return info


def names(value):
    """Preserve named subjects and identifiers when dropping a headline kicker."""
    return {
        token.casefold()
        for i, token in enumerate(re.findall(r"[\w’'-]+", value))
        if (
            i
            and token[0].isupper()
            or any(c.isupper() for c in token[1:])
            or len(value.split()) == 1
        )
        and token.casefold() not in _STOP
    }


def headline(item, info):
    """Select complete source language, never manufacture a verb or drop a condition."""
    original = info["title"]
    if len(original) <= 72 and not original.endswith("?") and not _PREAMBLE.search(original):
        return
    # Retain a whole subtitle when the discarded kicker carries no constraint.
    parts = re.split(r": |\? | [–—] ", original, maxsplit=1)
    if len(parts) == 2:
        left, right = parts
        if (
            32 <= len(right) <= 72
            and right[0].isupper()
            and len(right.split()) >= 6
            and not right.endswith("?")
            and not re.search(
                r"\d|\b(?:early|study|report|test|trial|research|pilot|simulation|may|could|if|can|would|might)\b",
                left,
                re.I,
            )
            and not _BOUND.search(left)
            and names(left) <= set(re.findall(r"[\w’'-]+", right.casefold()))
            and not _REFERENCE.search(right)
            and not re.search(r"\b(?:we|our|I|me|my|you|your|this|their|its)\b", right, re.I)
            and not re.match(r"^(?:[A-Z][a-z]+(?:ed|ing)|Built|Made|From|For|With) ", right)
            and len(terms(right) & terms(item.text[:1200])) >= 2
            and len(terms(right)) >= len(terms(left))
        ):
            info.update(title=right, headline=right)
            return
    anchors = terms(original)
    for i, s in enumerate(spans(item.text)[:4]):
        line = s.text
        words = line.split()
        if (
            not usable(line)
            or not 32 <= len(line) <= 73
            or len(words) < 5
            or not line.endswith(".")
        ):
            continue
        if (
            _REFERENCE.search(line)
            or _PREAMBLE.search(line)
            or _BOUND.search(line)
            or re.search(r"[,;:]|\d", line)
        ):
            continue
        if (
            not words[0][0].isupper()
            or words[0].lower() not in anchors
            or len(terms(line) & anchors) < min(2, len(anchors))
            and not original.endswith("?")
        ):
            continue
        if names(original) - set(re.findall(r"[\w’'-]+", line.casefold())):
            continue
        if i and _BOUND.search(item.text[: s.offset]):
            continue
        following = spans(item.text[s.offset + len(line) :].lstrip())
        if not following or not usable(following[0].text, 20) or _qualification(following[0].text):
            continue
        detail = following[0].text
        if len(detail) > 220 or not (
            _REFERENCE.search(detail) or detail.startswith("You can ") or terms(detail) & anchors
        ):
            continue
        if (
            info["summary"] != item.text
            and _BOUND.search(info["summary"])
            and info["summary"] not in line + " " + detail
        ):
            continue
        info.update(
            title=line[:-1], headline=line[:-1], summary=detail, evidence=[item.title, line, detail]
        )
        return
