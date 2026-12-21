"""Explicit local project watches, independent of ranking and votes."""

import re
from datetime import timedelta

from .archive import stamp
from .core import clean, fold
from .i18n import tr


def watch(db, name, remove=False):
    name = clean(name)
    if not 2 <= len(name) <= 80 or not any(c.isalnum() for c in name):
        raise ValueError(tr("Usá un nombre de 2 a 80 caracteres", "Use a 2–80 character name"))
    if remove:
        db.conn.execute("DELETE FROM projects WHERE term=?", (fold(name),))
    else:
        db.conn.execute("INSERT OR IGNORE INTO projects VALUES (?,?)", (fold(name), name))


def advice(title, code=False):
    t = fold(clean(title)).replace("no longer supports", "drops support for")
    if "?" not in t and not re.search(
        r"\b(no|not|never|may|might|could|will|plans?|would|podria|planea|sin|rumou?rs?|beta prevista)\b|n't",
        t,
    ):
        if re.search(
            r"\b(breaking changes?|drops support|removes support|deprecates|"
            r"elimina el soporte|deja de admitir|deja de soportar|cambios incompatibles)\b",
            t,
        ):
            return tr(
                "Compatibilidad · Revisá las dependencias afectadas antes de actualizar.",
                "Compatibility · Check affected dependencies before upgrading.",
            )
        if re.search(
            r"\b(?:fix(?:es|ed) (?:a |the )?(?:regression|crash|compatibility issue)|"
            r"corrige (?:una? |la |el )?(?:regresion|fallo|incompatibilidad))\b",
            t,
        ):
            return tr(
                "Corrección anunciada · Repetí la tarea afectada antes de actualizar.",
                "Reported fix · Retest the affected task before upgrading.",
            )
        if re.search(
            r"\b(?:breaks|regression in|rompe|regresion en)\b.{0,45}"
            r"\b(?:builds?|plugins?|workflows?|extensions?|api|ci|integrations?|imports?|"
            r"compilacion|extensiones?|integraciones?|flujos?|compatibilidad|compatibility)\b",
            t,
        ):
            return tr(
                "Reporte de fallo · Contrastá la versión y el entorno con el aviso del proyecto.",
                "Reported issue · Check the version and environment against the project notice.",
            )
        if re.search(
            r"\b(adds support for|now supports|ahora admite|"
            r"(?:incorpora|agrega|anade) soporte para)\b",
            t,
        ):
            return tr(
                "Nuevo soporte · Repetí una tarea con la función y compará errores y tiempo.",
                "New support · Repeat a task with the feature and compare errors and time.",
            )
    if code:
        return tr(
            "Código anunciado · Revisá los requisitos e intentá reproducir el ejemplo mínimo.",
            "Code announced · Check requirements and try reproducing the minimal example.",
        )
    return ""


def project_advice(item, code=False):
    """Attribute title-based warnings without treating a user report as a release note."""
    from .feeds import COMMUNITY

    hint = advice(item.title, code)
    if not hint:
        return ""
    if item.kind == "community" or item.feed in COMMUNITY:
        hint = tr("Comunidad · ", "Community · ") + hint
    target = re.search(
        r"\b(?:drops support for|removes support for|no longer supports|deprecates|"
        r"elimina el soporte para|deja de admitir|deja de soportar)\s+(.{1,70})$",
        clean(item.title),
        re.I,
    )
    if target and not code:
        hint = hint.rsplit(" · ", 1)[0] + tr(
            f" · Antes de actualizar, comprobá si dependés de «{target[1]}».",
            f" · Before upgrading, check whether you rely on “{target[1]}”.",
        )
    return hint


def change_label(d):
    """Classify a complete source passage, never infer a change from a project match."""
    from .feeds import COMMUNITY

    item = d.primary
    if d.status != "weekly" or item.kind != "news" or item.feed in COMMUNITY:
        return ""
    quote = clean(d.passage)
    if (
        not quote.endswith(".")
        or len(quote) > 220
        or "…" in quote
        or "..." in quote
        or quote not in clean(item.text)
        or fold(quote.rstrip(".")) == fold(clean(item.title).rstrip("."))
    ):
        return ""
    text = fold(quote)
    if re.search(
        r"\?|\b(?:not|never|may|might|could|will|would|plans?|planned|expected|rumou?rs?|"
        r"no|nunca|podria|planea|previsto|proximamente)\b|n't",
        text,
    ):
        return ""
    if re.search(r"\b(?:public preview|private preview|beta|vista previa)\b", text):
        if re.search(r"\b(?:now|introduced|available|ahora|disponible)\b", text):
            return tr("Vista previa", "Preview")
        return ""
    if re.search(
        r"\b(?:deprecated|deprecates|drops support for|removes support for|deja de admitir|retira el soporte)\b",
        text,
    ):
        return tr("Compatibilidad", "Compatibility")
    if re.search(
        r"\b(?:fixed (?:a|an|the)|fixes (?:a|an|the)|corrige (?:un|una|el|la)|corregimos (?:un|una|el|la)) (?:bug|issue|error|regression|crash|fallo|regresion)\b",
        text,
    ):
        return tr("Corrección", "Fix")
    if re.search(
        r"\b(?:now generally available|now available|ya disponible|ya esta disponible)\b", text
    ):
        return tr("Disponibilidad", "Availability")
    if re.search(
        r"\b(?:you can now|now (?:supports|includes|allows|lets)|ahora (?:permite|admite|incluye|podes|puedes)|ya (?:puedes|podes))\b",
        text,
    ):
        return tr("Nueva función", "New feature")
    return ""


def patterns(db):
    return [
        (re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)"), name)
        for term, name in db.conn.execute("SELECT term,name FROM projects ORDER BY term")
    ]


def matches(projects, title):
    title = fold(clean(title))
    return [name for pattern, name in projects if pattern.search(title)]


def _versions(db, key, item):
    """Show only versions observed for the same work, in decision order."""
    if not item.version or not item.work_id:
        return clean(item.version or "")
    rows = db.conn.execute(
        """
        SELECT json_extract(p.raw, '$.version') FROM decisions d
        JOIN publications p ON p.fingerprint=json_extract(d.detail,'$.primary')
        WHERE d.work=? AND json_extract(p.raw,'$.work_id')=? ORDER BY d.id
    """,
        (key, item.work_id),
    )
    versions = []
    for (value,) in rows:
        if value and (not versions or versions[-1] != value):
            versions.append(value)
    return " → ".join(clean(value) for value in versions[-3:])


def report(db, now, interactive=False):
    projects = patterns(db)
    if not projects and interactive:
        return tr("Pulsá + y escribí el nombre de un proyecto.", "Press + and type a project name.")
    if not projects:
        return tr(
            'Seguí un proyecto con radar watch "Nombre"', 'Follow a project with radar watch "Name"'
        )
    lines = [tr("Proyectos · últimos 30 días", "Projects · last 30 days")]
    if interactive:
        lines.append(tr("◆ Sin leer o actualizado    ◇ Leído", "◆ Unread or updated    ◇ Read"))
    groups = {name: [] for _, name in projects}
    seen = {name: set() for name in groups}
    rows = db.conn.execute(
        """
        SELECT w.key, w.published, json_extract(p.raw,'$.title') FROM works w JOIN decisions d ON d.id=w.latest
        JOIN publications p ON p.fingerprint=json_extract(d.detail,'$.primary')
        WHERE (w.approved=1 OR w.status='withdrawn') AND w.published BETWEEN ? AND ?
        ORDER BY w.published DESC,w.key
    """,
        (stamp(now - timedelta(days=30)), stamp(now)),
    )
    for key, published, raw_title in rows:
        title = clean(raw_title)
        for name in matches(projects, raw_title):
            card = db.get(key)
            p = card.decision.primary
            withdrawn = card.decision.status == "withdrawn"
            versions = _versions(db, key, p)
            event = (fold(title), p.url, versions, withdrawn, card.code_url)
            if event in seen[name]:
                continue
            seen[name].add(event)
            hint = tr("Retirado", "Withdrawn") if withdrawn else project_advice(p, card.code_url)
            label = change_label(card.decision)
            if label:
                action = hint.partition(" · ")[2]
                hint = label + " · " + clean(card.decision.passage)
                if action and not interactive:
                    hint += "\n    " + action
            elif interactive:
                hint = hint.rsplit(" · ", 1)[0]
            history = " · ".join(filter(None, (versions, hint)))
            state = (
                tr("Actualizado", "Updated")
                if card.changed
                else (tr("Leído", "Read") if card.read else tr("Sin leer", "Unread"))
            )
            groups[name].append(
                f"  {published[:10]} · {state} · {title}"
                + ("\n    " + history if history else "")
                + "\n    "
                + clean(p.url)
                + ("\n    " + card.code_url if card.code_url and not withdrawn else "")
            )
    for name, entries in groups.items():
        lines.extend(["", name, *(entries or [tr("  Sin coincidencias", "  No matches")])])
    return "\n".join(lines)


def candidates(title):
    """Prefer named releases, then offer phrases from the original headline."""
    title = re.sub(r"^(?:show|launch) hn:\s*", "", clean(title), flags=re.I)
    title = re.sub(r"^(?:Introducing|Announcing|Presentamos)\s+(?=[A-ZÁÉÍÓÚÑ])", "", title)
    lead = re.split(r":\s|\s+[—–|-]\s+|\s+v?\d+\.\d+", title, maxsplit=1)[0]
    choices = {}

    def add(name):
        if 2 <= len(name) <= 80 and any(c.isalpha() for c in name) and clean(name) == name:
            choices.setdefault(fold(name), name)

    if lead != title and len(lead.split()) <= 5:
        add(lead)
    words = list(re.finditer(r"\w+(?:[./-]\w+)*[+#]*", title))
    # A single-word subject can be the project even when later platforms are named.
    if (
        len(words) > 1
        and words[0].group()[0].isupper()
        and fold(words[1].group())
        in {
            "now",
            "for",
            "para",
            "adds",
            "introduces",
            "launches",
            "supports",
            "releases",
            "lets",
            "ahora",
            "agrega",
            "presenta",
            "lanza",
            "permite",
            "incorpora",
        }
    ):
        add(words[0].group())
    for group in re.finditer(r"(?<!\w)[A-ZÁÉÍÓÚÑ][\w.+#-]*(?:\s+[A-ZÁÉÍÓÚÑ][\w.+#-]*){0,3}", title):
        if len(group.group().split()) > 1 or group.start() or len(words) == 1:
            add(group.group())
    for word in words:
        add(word.group())
    for size in (2, 3):
        for i in range(len(words) - size + 1):
            add(title[words[i].start() : words[i + size - 1].end()])
    return list(choices.values())
