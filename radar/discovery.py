"""Local ranking and attribution for product news and community projects."""

import math
import re

from .conditions import qualifiers, result_sentence, title_terms
from .core import fold
from .i18n import tr
from .practice import ai_related, procedure, promotional, task

RELEASE = "Anuncio del proveedor"
_ACTION = re.compile(
    r"\b(?:automate\w*|tools?|cli|local(?:ly)?|coding|desktop|on.device|reus\w+|open.source|workflow\w*|build\w*|run\w*|test\w*|operat\w*|deploy\w*|workbench|preview|delivery|calls?|track\w*|watch\w*|record\w*|monitor\w*|control|compile\w*|entrega|seguimiento|seguir|reparto|programacion|flujo de trabajo|probar|automatiz\w*|herramientas?|ejecut\w*|constru\w*|controlar|desplegar|prueba\w*)\b"
)
_CHANGE = re.compile(
    r"\b(?:introducing|release[sd]?|releasing|announc\w*|rolls? out|rolling out|launch\w*|adds?|now|new|updated?|available|improv\w*|can|faster|reduce\w*|saves?|without|first|puede|ahora|permite|mejora|reduce|nuev[oa]s?|ahorra\w*)\b"
)
_NOISE = re.compile(
    r"\b(?:acquires|sues|contracted|revenue|facturacion|funding|webinar|sponsored|patrocinado|ofertas?|millionaires|millonarios|contrabando|exportaciones|patents|raises? \$\d+|rumou?rs?|giveaway|hiring|valuation|lawsuit|exploit|zero.day|bypass)\b"
)


def article(d):
    return d.primary.kind == "news" or RELEASE in d.signals


def headline(item):
    title = re.sub(r"^Show HN:\s*", "", item.title, flags=re.I).strip()
    return re.sub(r"\s+\([^()]*\b(?:Day|Part) \d+\)$", "", title, flags=re.I)


def similar(a, b):
    def words(s):
        return set(re.findall(r"\b[\w-]{3,}\b", fold(s))) - {
            "the",
            "new",
            "today",
            "from",
            "with",
            "and",
            "for",
            "show",
        }

    a, b = title_terms(a), title_terms(b)
    if a == b:
        return True
    # A different release, measurement or reversal can be the news itself.
    if qualifiers(a) != qualifiers(b):
        return False
    x, y = words(a), words(b)
    shared = len(x & y)
    if shared >= 3 and shared >= 0.65 * len(x | y):
        return True
    short, long = sorted((a, b), key=len)
    return shared >= 5 and bool(re.search(r"(?<!\w)" + re.escape(short) + r"(?!\w)", long))


def excerpt(item):
    """Only registered feeds. Never promote a secondary report to scientific evidence."""
    from .feeds import COMMUNITY, DIGEST, SOURCES
    from .preferences import title_topics

    source = SOURCES.get(item.feed)
    community = item.feed in COMMUNITY
    if (
        not source
        or item.kind != source.kind
        or not source.articles.fullmatch(item.url if community else item.url.split("?")[0])
    ):
        return ""
    title = headline(item)
    if not 16 <= len(title) <= 175 or _NOISE.search(fold(title)):
        return ""
    if item.kind == "lab":
        if not re.search(
            r"\b(?:introduc(?:e|ing)|releas(?:e|ed|ing)|launch(?:ed|ing)?|now available|rolling out|announc(?:e|ing))\b",
            fold(title + " " + item.text[:170]),
        ) or not re.search(
            r"\b(?:model\w*|agents?|api|tool\w*|software|transcri\w*)\b",
            fold(title + " " + item.text[:370]),
        ):
            return ""
    elif item.feed not in DIGEST or not (title_topics(item) or task(item)):
        return ""
    if community and not (
        _ACTION.search(fold(title))
        or _CHANGE.search(fold(title))
        or re.search(r"\b(?:robot\w*|agents?)\b", fold(title))
    ):
        return ""
    if item.feed == "hacker_news" and not item.text:
        return ""
    return lead(item, community)


def lead(item, community=False):
    title = headline(item)
    words = set(re.findall(r"\b\w{5,}\b", fold(title)))

    def value(sentence):
        overlap = len(words & set(re.findall(r"\b\w{5,}\b", fold(sentence))))
        return overlap + bool(_ACTION.search(fold(sentence))) + bool(_CHANGE.search(fold(sentence)))

    sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ¿¡]|[^\w\s])", item.text)
    practical = task(item)
    options = [
        s
        for s in (sentences if practical else sentences[:10])
        if 48 <= len(s) <= 380
        and s.endswith((".", "!", "?"))
        and not s.endswith(("...", "U.S."))
        and not re.search(
            r"appeared first on|publicad[oa] primero en|^The post |^La entrada |https?://|^Hi HN|^Subscribe|^Table of contents|^Brought to you|^Find the full episode|^Upgrade to paid|previous post|^Read more|newsletter signup",
            s,
            re.I,
        )
    ]
    if practical:
        # Lists flattened by RSS often have parentheses instead of sentence stops.
        checklist = re.search(
            r"(?:\b(?:The|El|La) [\w -]{1,40} (?:must|should|debe) [^()]{5,100}\([^()]{3,100}\)\s*){2,3}",
            item.text,
        )
        if checklist and len(checklist[0]) <= 480 and procedure(checklist[0]):
            return checklist[0].strip()
        useful = [s for s in options if not promotional(s)]
        options = useful or options
        for sentence in useful:
            if re.match(r"^(?:It|This|They|That|Esto|Eso)\b", sentence):
                continue
            tail = item.text.partition(sentence)[2]
            follow = re.match(
                r" (?:He|She|I|It|This|The|Then|Luego|El|La|Esto) [^.!?]{8,200}[.!?](?= |$)", tail
            )
            pair = sentence + follow[0] if follow else ""
            if (
                pair
                and len(pair) <= 380
                and procedure(pair)
                and not procedure(sentence)
                and (follow[0].startswith((" It ", " This ", " Esto ")) or not procedure(follow[0]))
            ):
                return pair
            if procedure(sentence):
                return sentence
        examples = [
            s
            for s in options
            if re.search(
                r"\b(?:live demo|for example|i use|we built|we started|i recorded|how to|"
                r"before you ask|screenshares?|i find that|construi|he creado|the one catch|"
                r"checks? (?:what|whether)|automated validation|how (?:she|he|they) replaced|delegate|delega|"
                r"i spent|how (?:his|her|their) team|helps? (?:me|him|her)|por ejemplo|uso|automatizo)\b",
                fold(s),
            )
        ]
        if examples:
            example = max(examples, key=lambda s: (len(s) < 300, value(s), len(s) >= 75))
            # Keep a quoted, multi-sentence instruction intact.
            tail = item.text.partition(example)[2]
            quoted = re.match(r' I (?:gave|asked|then) [^“"]{0,120}(?:“[^”]+”|"[^"]+")', tail)
            if quoted and len(example) + quoted.end() <= 380:
                return example + quoted[0]
            if sentences.index(example) and re.match(r"^(?:It|This|They|That|Esto|Eso)\b", example):
                previous = sentences[sentences.index(example) - 1]
                if previous in useful and len(previous) + len(example) < 380:
                    return previous + " " + example
            return example
    if not community:
        results = [s for s in options if result_sentence(s)]
        if results:
            return max(results, key=value)
    lead = max(options, key=value, default=item.title if community else "")
    if lead and lead in sentences:
        # Pair a plain-language problem with its solution before technical setup.
        for left, right in zip(sentences[:3], sentences[1:4], strict=False):
            if (
                left in options
                and right in options
                and len(left) + len(right) < 330
                and re.search(r"\b(?:can now|now lets|now allows)\b", right, re.I)
            ):
                return left + " " + right
        idx = sentences.index(lead)
        for other in sentences[idx + 1 : idx + 2]:
            if (
                other in options
                and len(other) + len(lead) < 310
                and re.match(r"^(?:These|This|It|They|That) ", other)
            ):
                lead += " " + other
    return lead


def brief(d):
    from .feeds import COMMUNITY

    item = d.primary
    title = headline(item)
    info = dict(
        title=title, headline=title, summary=d.passage, evidence=[item.title, d.passage], news=True
    )
    if tip := task(item):
        info["task"] = tip
    if item.feed in COMMUNITY:
        info["limit"] = tr(
            "Publicación de la comunidad. Abrí la discusión para consultar la fuente.",
            "Community submission. Open the discussion for the original source.",
        )
        if d.passage == item.title:
            info["summary"] = tr(
                "El envío solo incluye el titular. La discusión enlaza al original.",
                "This submission provides a headline only. The discussion links to the original.",
            )
            info["evidence"] = [item.title]
    if RELEASE in d.signals:
        info["limit"] = tr(
            "Anuncio del proveedor, sin verificación independiente de RADAR.",
            "Vendor announcement. RADAR has not independently tested this claim.",
        )
    from .feeds import DIGEST
    from .i18n import english
    from .news_english import edit

    source = DIGEST.get(item.feed)
    if english() and source and source.language == "en":
        return edit(item, info)
    return info


def score(card, age, affinity, points, *, curated=False):
    from .feeds import COMMUNITY

    d = card.decision
    item = d.primary
    text = fold(item.title + " " + d.passage)
    project = item.feed in COMMUNITY
    relevance = max(0, min(1, 0.35 + affinity / 3))
    utility = min(1, len(set(_ACTION.findall(text))) / 2)
    freshness = max(0, 1 - age / 120) if age <= 48 else max(0, 0.45 - (age - 48) / 160)
    impact = 0.5 * bool(_CHANGE.search(text)) + 0.5 * bool(
        re.search(
            r"\d+%|\b(?:automation|automatizacion|agentes?|herramientas?|codigo abierto|robot\w*|agents?|tools?|open.source)\b",
            text,
        )
    )
    quality = 0.45 if project else 0.8
    if not article(d):
        quality = min(1, d.score / 20)
        impact = quality
    if project and d.passage == item.title:
        quality = 0.2
    if len(item.title) > 85 and article(d):
        utility *= 0.75
    interest = min(1, math.log1p(points) / math.log(501))
    total = (
        30 * relevance + 20 * utility + 20 * freshness + 15 * impact + 10 * quality + 5 * interest
    )

    if curated and item.kind == "news":
        if task(item):
            if procedure(d.passage):
                return total + 28 + 12 * (1 - freshness)
            return (
                total - 10
                if promotional(d.passage)
                else total + (18 if len(d.passage) >= 65 else 5)
            )
        if not ai_related(item):
            return total - 25
    return total


def section(d):
    """Soft diversity groups, independent of publisher and reading language."""
    if not article(d):
        return "research"
    title = fold(d.primary.title)
    if re.search(
        r"\b(?:robot\w*|humanoids?|autonomous vehicles?|material\w*|medical|industrial|manufactur\w*|surgery|delivery|reparto)\b",
        title,
    ):
        return "applied"
    if re.search(
        r"\b(?:cli|app|tool\w*|sdk|workflow\w*|editor|desktop|open.source|self.hosted|plugin|local|linter|software|herramienta\w*)\b",
        title,
    ):
        return "tools"
    if RELEASE in d.signals or re.search(
        r"\b(?:agents?|ai|ia|models?|modelos?|llms?|training|inference)\b", title
    ):
        return "capabilities"
    return "discovery"
