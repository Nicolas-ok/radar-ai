"""Reading lists derived from approved work. Never allocate a daily slot here."""

from .core import DAILY_LIMIT, clean
from .preferences import topics
from .sync import local_time

FILTERS = ("Todas", "Sin leer", "Con afinidad", "Otros temas")


def with_week(db, now, edition):
    if len(edition) >= DAILY_LIMIT:
        return edition, set()
    from .castellano import brief, publishable

    fixed = {c.key for c in edition}
    prefs = db.preferences()
    pool = []
    for card in db.listing("week", now):
        d = card.decision
        if card.key in fixed or card.vote < 0 or d.status == "withdrawn" or not publishable(d):
            continue
        if d.status == "weekly":
            story = brief(d) or {}
            if not all(story.get(name) for name in ("summary", "use", "limit", "evidence")):
                continue
        boost, _ = prefs.adjust(card)
        pool.append((card, d.score + boost, next(iter(topics(d.primary)), None)))
    pool.sort(key=lambda entry: (entry[0].read, -entry[1]))
    extra = []
    seen = {next(iter(topics(c.decision.primary)), None) for c in edition}
    while pool and len(extra) + len(edition) < DAILY_LIMIT:
        first, score, theme = pool[0]
        pick = 0
        if db.personalize and theme and theme in seen and len(extra) + len(edition) >= 3:
            for i, (other, points, subject) in enumerate(pool[1:], 1):
                if other.read != first.read or score - points > 1:
                    break
                if subject and subject not in seen and prefs.adjust(other)[0] >= 0:
                    pick = i
                    break
        card, _, theme = pool.pop(pick)
        extra.append(card)
        seen.add(theme)
    return edition + extra, {c.key for c in extra}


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
    lines = ["Criterio editorial", title, "", "Fuente y fecha", clean(d.primary.source)]
    if d.published_at:
        lines.append(local_time(d.published_at))
    lines += ["", "Qué detectó RADAR", *("· " + signal for signal in d.signals), *d.reasons]
    row = db.conn.execute(
        "SELECT day,preference FROM ranking WHERE work=? ORDER BY day DESC LIMIT 1", (card.key,)
    ).fetchone()
    if row:
        delta = f"{row[1]:+.2f}".replace(".", ",")
        effect = (
            f"Ajuste por afinidad al elegir · {delta}"
            if row[1]
            else "La afinidad no modificó el puntaje."
        )
        lines += ["", f"Edición del {row[0]}", effect]
    labels = topics(d.primary)
    if labels:
        lines += ["", "Tus temas", " · ".join(labels)]
    if card.vote:
        lines.append(
            "Tu voto favorece estos temas."
            if card.vote > 0
            else "Tu voto reduce el peso de estos temas."
        )
    if not db.personalize:
        lines.append("Personalización desactivada.")
    lines += [
        "",
        "El filtro compara lo que informa la fuente. No verifica el experimento.",
    ]
    return lines
