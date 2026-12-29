"""Reading lists derived from approved work. Never allocate a daily slot here."""

from .conditions import body_terms, conflicts
from .core import DAILY_LIMIT, clean
from .i18n import english, label, tr
from .practice import essentials
from .preferences import topics
from .sync import local_time

FILTERS = ("Todas", "Sin leer", "Con afinidad", "Otros temas")


def _connected(title, summary):
    """A discussion excerpt must add detail about the advertised project."""
    import re

    from .core import fold

    def terms(text):
        return set(re.findall(r"\b[\w-]{4,}\b", fold(text))) - {
            "with", "that", "this", "from", "your", "have", "into", "they", "their",
            "para", "como", "este", "esta", "sobre", "entre",
        }

    subject, detail = terms(title), terms(summary)
    return len(subject & detail) >= 2 and len(detail - subject) >= 3


def with_week(db, now, edition, *, curated=False, bilingual=False):
    from collections import Counter

    from .archive import local_day
    from .castellano import edition_brief, publishable
    from .discovery import article, section, similar
    from .discovery import score as relevance
    from .feeds import COMMUNITY, SOURCES

    prefs = db.preferences()
    health = db.health() if hasattr(db, "health") else {}
    interest = (
        {
            url: points
            for key in COMMUNITY
            for url, points in health.get(key, {}).get("interest", {}).items()
        }
        if isinstance(health, dict)
        else {}
    )
    updates = {c.key: c for c in db.listing("updates", now) if c.code_pending}
    edition = [*updates.values(), *(c for c in edition if c.key not in updates)]
    pinned = {c.key for c in edition}
    pool = []
    tasks = {}
    shown_tasks = set()
    for card in [*edition, *(c for c in db.listing("week", now) if c.key not in pinned)]:
        d = card.decision
        if d.status == "withdrawn":
            if card.key in pinned:
                pool.append((card, float("inf"), None, True))
            continue
        if card.vote < 0 or not d.published_at:
            continue
        if not publishable(d) and not (
            curated and (english() or bilingual) and (edition_brief(d) or {}).get("quote_only")
        ):
            continue
        if card.key in updates:
            pool.append((card, float("inf"), None, True))
            continue
        practical = ""
        if article(d):
            source = SOURCES.get(d.primary.feed)
            original = (source.language if source else "") or "en"
            if not bilingual and original != ("en" if english() else "es"):
                continue
            if curated:
                story = edition_brief(d) or {}
                practical = story.get("task", "")
                title = story.get("headline") or story.get("title", "")
                summary = story.get("summary", "")
                if not summary or summary.startswith(title.rstrip(".!?")):
                    continue
                if d.primary.feed in COMMUNITY:
                    if d.passage == d.primary.title or not _connected(title, summary):
                        continue
        elif curated:
            story = edition_brief(d) or {}
            if story.get("quote_only") and not (english() or bilingual):
                continue
            # A measurement template alone cannot name the application.
            if story.get("family") and not story.get("headline"):
                continue
        age = (now - d.published_at).total_seconds() / 3600
        boost, _ = prefs.adjust(card)
        score = relevance(card, age, boost, interest.get(d.primary.url, 0), curated=curated)
        if practical:
            tasks[card.key] = practical
        if card.key in pinned:
            score += 3
        if card.vote:
            score -= 14
        # Older recommendations must earn space even when slots are empty.
        if not curated and card.key not in pinned and score < 30:
            continue
        current = local_day(d.published_at) == local_day(now)
        theme = next(iter(topics(d.primary)), None)
        # Give unfamiliar subjects a chance today, but require stronger
        # evidence of relevance to bring them back later in the week.
        if curated and not practical and not current and not theme and boost <= 0:
            score -= 10
        pool.append((card, score, theme, current))

    if (
        not curated
        and len(edition) == DAILY_LIMIT
        and pinned.issubset({c.key for c, *_ in pool})
        and not any(article(c.decision) for c in edition)
        and all(not c.read and c.vote >= 0 for c in edition)
    ):
        return edition, {
            c.key
            for c in edition
            if c.decision.published_at and local_day(c.decision.published_at) != local_day(now)
        }
    selected = []
    counts = Counter()
    themes = Counter()
    sections = Counter()
    headlines = []
    articles = 0

    def priority(entry):
        card, score, theme, _ = entry
        d = card.decision
        # Favor a mix, without filling a quota with stale stories.
        if article(d):
            score += max(0, 4 - articles) - 5 * counts[d.primary.source]
        if theme:
            score -= 4 * themes[theme]
            # A second older take on a covered topic needs a stronger case.
            if themes[theme] and d.published_at and (now - d.published_at).days >= 3:
                score -= 6
        if tasks.get(card.key) in shown_tasks:
            score -= 4
        score -= 3 * max(0, sections[section(d)] - 2)
        return (d.status == "withdrawn", card.code_pending or not card.read, score)

    while pool and len(selected) < DAILY_LIMIT:
        entry = max(pool, key=priority)
        pool.remove(entry)
        card, _, theme, current = entry
        if curated and card.decision.status != "withdrawn":
            # Compare marginal value after diversity and familiarity penalties.
            if priority(entry)[2] < (50 if current else 55):
                continue
        item = card.decision.primary
        if article(card.decision):
            terms = body_terms(item.text)
            if counts[item.source] >= 2 or any(
                similar(item.title, title) and not conflicts(terms, other)
                for title, other in headlines
            ):
                continue
            headlines.append((item.title, terms))
            counts[item.source] += 1
            articles += 1
        themes[theme] += 1
        sections[section(card.decision)] += 1
        if card.key in tasks:
            shown_tasks.add(tasks[card.key])
        selected.append((card, current))
    if curated:
        # Prefer unread examples from this week over older or already read ones.
        examples = sorted(
            (c for c, _ in selected),
            key=lambda c: (
                c.read,
                (now - c.decision.published_at).days if c.decision.published_at else 7,
            ),
        )
        top = essentials(examples)
        selected.sort(key=lambda pair: pair[0].key not in top)
    else:
        selected.sort(key=lambda pair: not pair[1])
    return [c for c, _ in selected], {c.key for c, current in selected if not current}


def filtered(db, cards, index):
    if not index:
        return cards
    if index == 1:
        return [c for c in cards if not c.read or c.code_pending]
    prefs = db.preferences()
    if index == 2:
        return [c for c in cards if c.vote > 0 or (not c.vote and prefs.adjust(c)[0] > 0)]
    return [
        c for c in cards if not c.vote and topics(c.decision.primary) and prefs.adjust(c)[0] == 0
    ]


def vote_feedback(db, card, key, *, compact=False):
    if not db.personalize:
        if compact:
            return tr("Personalización apagada", "Personalization off")
        return tr("Voto local · personalización desactivada", "Local vote · personalization off")
    if card.decision.status == "withdrawn":
        if compact:
            return tr("Nota retirada", "Withdrawn story")
        return tr(
            "Nota retirada · voto sin efecto en tus temas",
            "Withdrawn story · no change to your topics",
        )
    labels = topics(card.decision.primary)
    if not labels:
        if compact:
            return tr("Sin tema reconocido", "No recognized topic")
        return tr("Voto local · sin tema reconocido", "Local vote · no recognized topic")
    direction = (
        tr("Más prioridad para ", "Higher priority for ")
        if key == "+"
        else tr("Menos prioridad para ", "Lower priority for ")
    )
    subject = label(labels[0]) if len(labels) == 1 else tr(
        f"{len(labels)} temas", f"{len(labels)} topics"
    )
    if compact:
        return ("+ " if key == "+" else "− ") + subject
    return direction + subject + tr(" · próxima selección", " · next selection")


def explain(db, card, title):
    d = card.decision
    lines = [
        tr("Criterio editorial", "Editorial criteria"),
        title,
        "",
        tr("Fuente y fecha", "Source and date"),
        clean(d.primary.source),
    ]
    if d.published_at:
        lines.append(local_time(d.published_at))
    lines += [
        "",
        tr("Qué detectó RADAR", "What RADAR found"),
        *("· " + label(signal) for signal in d.signals),
        *map(label, d.reasons),
    ]
    row = db.conn.execute(
        "SELECT day,preference FROM ranking WHERE work=? ORDER BY day DESC LIMIT 1", (card.key,)
    ).fetchone()
    if row:
        delta = f"{row[1]:+.2f}".replace(".", tr(",", "."))
        effect = (
            (
                f"Affinity at selection · {delta}"
                if english()
                else f"Ajuste por afinidad al elegir · {delta}"
            )
            if row[1]
            else tr("La afinidad no modificó el puntaje.", "Affinity did not change the score.")
        )
        lines += ["", (f"Edition for {row[0]}" if english() else f"Edición del {row[0]}"), effect]
    from .discovery import section

    group = {
        "tools": tr("Herramientas", "Tools"),
        "applied": tr("Tecnología aplicada", "Applied technology"),
        "research": tr("Investigación", "Research"),
        "capabilities": tr("Capacidades", "Capabilities"),
        "discovery": tr("Exploración", "Discovery"),
    }[section(d)]
    boost, _ = db.preferences().adjust(card)
    lines += ["", group, tr("Afinidad actual", "Current affinity") + f" · {boost:+.2f}"]
    labels = topics(d.primary)
    if labels:
        lines += ["", tr("Tus temas", "Your topics"), " · ".join(map(label, labels))]
    if card.vote and db.personalize:
        lines.append(vote_feedback(db, card, "+" if card.vote > 0 else "-"))
        if labels and d.status != "withdrawn":
            lines.append(tr(
                "El voto se reparte entre los temas. El peso de la fuente no cambia.",
                "The vote is shared across topics. The source keeps its priority.",
            ))
    if not db.personalize:
        lines.append(tr("Personalización desactivada.", "Personalization disabled."))
    lines += [
        "",
        tr(
            "El filtro compara lo que informa la fuente. No verifica el experimento.",
            "The filter checks what the source reports. It does not verify the experiment.",
        ),
    ]
    return lines
