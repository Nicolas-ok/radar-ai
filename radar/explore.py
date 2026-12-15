"""Reading lists derived from approved work. Never allocate a daily slot here."""

from .core import DAILY_LIMIT, clean
from .i18n import english, label, tr
from .preferences import topics
from .sync import local_time

FILTERS = ("Todas", "Sin leer", "Con afinidad", "Otros temas")


def with_week(db, now, edition):
    from collections import Counter

    from .archive import local_day
    from .castellano import publishable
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
    pinned = {c.key for c in edition}
    pool = []
    for card in [*edition, *(c for c in db.listing("week", now) if c.key not in pinned)]:
        d = card.decision
        if d.status == "withdrawn":
            if card.key in pinned:
                pool.append((card, float("inf"), None, True))
            continue
        if card.vote < 0 or not publishable(d) or not d.published_at:
            continue
        if article(d):
            source = SOURCES.get(d.primary.feed)
            original = (source.language if source else "") or "en"
            if original != ("en" if english() else "es"):
                continue
        age = (now - d.published_at).total_seconds() / 3600
        boost, _ = prefs.adjust(card)
        score = relevance(card, age, boost, interest.get(d.primary.url, 0))
        if card.key in pinned:
            score += 3
        if card.vote:
            score -= 14
        if card.key not in pinned and score < 30:
            continue
        current = local_day(d.published_at) == local_day(now)
        pool.append((card, score, next(iter(topics(d.primary)), None), current))

    if (
        len(edition) == DAILY_LIMIT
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
        score -= 3 * max(0, sections[section(d)] - 2)
        return (d.status == "withdrawn", not card.read, score)

    while pool and len(selected) < DAILY_LIMIT:
        entry = max(pool, key=priority)
        pool.remove(entry)
        card, _, theme, current = entry
        item = card.decision.primary
        if article(card.decision):
            if counts[item.source] >= 2 or any(similar(item.title, other) for other in headlines):
                continue
            headlines.append(item.title)
            counts[item.source] += 1
            articles += 1
        themes[theme] += 1
        sections[section(card.decision)] += 1
        selected.append((card, current))
    selected.sort(key=lambda pair: not pair[1])
    return [c for c, _ in selected], {c.key for c, current in selected if not current}


def filtered(db, cards, index):
    if not index:
        return cards
    if index == 1:
        return [c for c in cards if not c.read]
    prefs = db.preferences()
    if index == 2:
        return [c for c in cards if c.vote > 0 or (not c.vote and prefs.adjust(c)[0] > 0)]
    return [
        c for c in cards if not c.vote and topics(c.decision.primary) and prefs.adjust(c)[0] == 0
    ]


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
    if card.vote:
        lines.append(
            tr("Tu voto favorece estos temas.", "Your vote favors these topics.")
            if card.vote > 0
            else tr(
                "Tu voto reduce el peso de estos temas.",
                "Your vote gives these topics less weight.",
            )
        )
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
