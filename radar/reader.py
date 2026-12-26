"""One-column, plain text reader. Only the interactive loop emits terminal controls."""

import json
import re
import shutil
import textwrap
import unicodedata
from datetime import timedelta

from .archive import stamp
from .conditions import conditions, prior_passages, revision_note
from .core import canonical_url, clean, fold
from .i18n import english, tr
from .i18n import label as translated
from .practice import essentials
from .releases import planned
from .sync import coverage, health_lines, local_time

KIND = {
    "preprint": "preprint",
    "lab": "evaluación propia",
    "journal": "artículo",
    "news": "cobertura",
    "community": "comunidad",
}
VIEWS = {"today": "", "week": "Siete días", "follow": "En seguimiento", "saved": "Guardados"}
STATUS = {
    "weekly": "Solo semana",
    "eligible": "Apto",
    "reject": "Descarte",
    "follow": "En seguimiento",
    "withdrawn": "Retirado",
}


def clip(value, width):
    s = clean(value)
    size = 0
    for i, c in enumerate(s):
        size += (
            0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
        )
        if size > width:
            return s[: max(0, i - 1)].rstrip() + "…"
    return s


def _focus(passage, width=75):
    sentences = re.split(r"(?<=[.!?])\s+", passage)

    def weight(s):
        return (
            bool(re.search(r"\d+\s*(?:%|×)|(?:from|del?) \d|\bprove\b|desapareci", fold(s))),
            bool(re.search(r"\d", s)),
        )

    s = max(sentences, key=weight)
    match = re.search(r"\d+(?:\.\d+)?\s*(?:%|×)|(?:from|del?) \d", s)
    if match and match.end() > width - 4:
        start = s.find(" ", max(0, match.start() - width // 2))
        if 0 < start < match.start():
            return "…" + s[start:]
    return s


def _label(card):
    d = card.decision
    from .discovery import RELEASE
    from .feeds import COMMUNITY

    if RELEASE in d.signals:
        return tr("anuncio", "announcement")
    if d.primary.feed in COMMUNITY:
        return tr("discusión", "discussion")
    if d.primary.kind == "news":
        from .feeds import DIGEST

        source = DIGEST.get(d.primary.feed)
        if source and source.language != ("en" if english() else "es"):
            return tr("original en inglés", "Spanish original")
        return tr("nota periodística", "article")
    if card.reviewed:
        return translated(KIND[d.primary.kind]) + tr(
            " · revisión local · sin réplica", " · local review · unreplicated"
        )
    if d.status == "withdrawn":
        return tr("Retirado · resultado invalidado", "Withdrawn · invalid result")
    if d.primary.kind == "preprint":
        return tr("preprint · resultado preliminar", "preprint · preliminary result")
    return translated(KIND[d.primary.kind]) + tr(
        " · sin réplica confirmada", " · no confirmed replication"
    )


def _title(card, summary):
    if card.decision.status == "withdrawn":
        return tr("Trabajo retirado · consultá el aviso", "Withdrawn paper · read the notice")
    return (
        summary["title"] if summary else re.sub(r"https?://\S+", "…", card.decision.primary.title)
    )


def _style(text, code, enabled):
    return f"\033[{code}m{text}\033[0m" if enabled and text else text


def _wrap_preview(text, limit):
    # Balance two sentences instead of leaving the last word on a line by itself.
    parts = re.split(r"(?<=[.!?])\s+", text)
    if len(parts) == 2 and all(len(part) <= limit for part in parts):
        return parts
    for length in range(min(limit, max(40, len(text) // 2)), limit + 1):
        lines = textwrap.wrap(text, length, break_long_words=False, break_on_hyphens=False)
        if len(lines) <= 2:
            return lines
    lines = textwrap.wrap(parts[0], limit, break_long_words=False)
    return lines if len(lines) <= 2 else [textwrap.shorten(parts[0], limit, placeholder="…")]


def _keys(labels, width, styled):
    shortcuts = []
    for key, label in labels:
        value = key + " " + label
        if len("    ".join([*shortcuts, value])) > width:
            break
        shortcuts.append(value)
    return "    ".join(
        _style(k, "1", styled) + " " + v
        for k, v in (shortcut.split(" ", 1) for shortcut in shortcuts)
    )


def original_url(card):
    """Keep the publisher's URL intact, including fragments and repeated parameters."""
    url = card.decision.primary.url
    if not url or any(c.isspace() or unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in url):
        return ""
    return url if canonical_url(url) else ""


def _link_line(card):
    return original_url(card) or tr("Enlace no disponible", "Link unavailable")


def priority_heading(index, total, count=3):
    if index < count:
        return tr("Lo imprescindible", "Essentials") + f" · {min(total, count)}"
    return tr("También te puede interesar", "Also worth reading") + f" · {total - count}"


def front(
    cards,
    summaries,
    header,
    width=80,
    cursor=None,
    message="",
    page="",
    empty="",
    *,
    rows=24,
    styled=False,
    recap=(),
    tiered=False,
    include_links=False,
):
    interactive = cursor is not None
    styled = styled and interactive
    raw = not any(summaries)
    # Only add terminal styling after cleaning and measuring the visible text.
    head = "    ".join(clean(part) for part in header.split("    "))
    if len(head) > width:
        head = clip(head, width)
    brand, space, coverage_text = head.partition("    ")
    lines = [_style(brand, "1", styled) + space + coverage_text]
    labels = {(clean(c.decision.primary.source).split(" · ")[0], _label(c)) for c in cards}
    shared = interactive and len(cards) > 1 and len(labels) == 1 and width >= 54
    notes = []
    if shared:
        source, kind = next(iter(labels))
        notes.append(f"{source} · {kind}")
    if cards and all(c.read and not c.code_pending for c in cards):
        notes.append(tr("Edición leída", "Edition read"))
    if raw and cards:
        notes.append(tr("Extracto original", "Original excerpt"))
    if notes:
        lines.append(_style(clip(" · ".join(notes), width), "2", styled))
    count = len(essentials(cards)) if tiered else 0
    blocks = []
    for n, (card, summary) in enumerate(zip(cards, summaries, strict=True)):
        d = card.decision
        flags = (tr("Leído · ", "Read · ") if card.read and not card.code_pending else "") + (
            tr("Guardado · ", "Saved · ") if card.saved else ""
        )
        if card.code_pending:
            flags += tr("Código anunciado · ", "Code announced · ")
        elif card.changed:
            flags += tr("Actualizado · ", "Updated · ")
        passage = reading_text(summary) if summary else _focus(d.passage, width - 5)
        passage = clean(re.sub(r"https?://\S+", "…", passage))
        if summary and summary.get("translated"):
            passage = "Qwen · " + passage
        if not raw and not summary:
            passage = tr("Extracto original · ", "Original excerpt · ") + passage
        if d.status == "withdrawn":
            passage = tr(
                "La fuente retiró el resultado. Abrí la ficha para leer el aviso.",
                "The source withdrew this result. Open the story for details.",
            )
        number = str(n + 1)
        prefix = ("› " if cursor == n else "  ") + number + "  "
        indent = " " * len(prefix)
        available = max(1, width - len(indent))
        headline = clean(_title(card, summary))
        src = clean(d.primary.source)
        meta = f"{clip(src.split(',')[0], 22)} · {_label(card)}"
        if not interactive:
            meta = meta.replace(
                tr("preprint · resultado preliminar", "preprint · preliminary result"),
                tr("estudio preliminar", "preliminary study"),
            )
        if len(headline) + len(flags) > available and not shared:
            meta = flags + meta
            flags = ""
        title = clip(flags + headline, available)
        line = _style(prefix + title, "1" if not card.read or cursor == n else "2", styled)
        if shared:
            author = src.partition(" · ")[2].split(",")[0]
            gap = min(available, 96) - len(title) - len(author)
            if author and gap >= 4 and width >= 96:
                line += " " * gap + _style(author, "2", styled)
        block = [line]
        if tiered and n in (0, count):
            block.insert(0, priority_heading(n, len(cards), count))
        elif not tiered and card.key in recap and (not n or cards[n - 1].key not in recap):
            block.insert(0, tr("De la semana", "This week"))
        # Linear output has room for both sides of a comparison.
        width_limit = min(available, 94)
        if not interactive and summary and (summary.get("keep_scope") or summary.get("quote_only") or summary.get("task")):
            parts = textwrap.wrap(passage, width_limit)
        else:
            parts = _wrap_preview(passage, width_limit)
        block.extend(indent + clip(part, available) for part in parts)
        if summary and summary.get("translated"):
            block.extend(indent + t for t in textwrap.wrap(summary["context"], available))
        if not interactive and summary and summary.get("semantic"):
            block.extend(
                indent + t
                for t in textwrap.wrap(
                    tr("Tema sugerido · ", "Suggested topic · ") + summary["semantic_action"],
                    available,
                )
            )
        if not interactive and summary and summary.get("use") and d.status != "withdrawn":
            for field in ("context", "use", "limit"):
                block.extend(
                    indent + clip(t, available)
                    for t in textwrap.wrap(clean(summary[field]), available)
                )
        if not interactive and d.status != "withdrawn":
            if change := revision_note(card):
                block.extend(indent + t for t in textwrap.wrap(change, available))
            if condition := conditions(d.primary):
                heading, quote = condition
                if quote != passage:
                    block.extend(indent + t for t in textwrap.wrap(f"{heading} · {quote}", available))
        if not shared:
            block.append(indent + _style(clip(meta, available), "2", styled))
        if include_links:
            block.append(indent + _link_line(card))
        blocks.append(block)
    if not cards:
        lines += ["", *textwrap.wrap(empty, max(1, width))]
    footer = []
    if interactive:
        if message or page:
            footer.append(clip(message or page, width))
        keys = (
            [
                (tr("1–9 y 0", "1–9 and 0"), tr("leer", "read")),
                ("g", tr("guardar", "save")),
                ("o", "original"),
            ]
            if cards
            else []
        )
        if width < 54 and keys:
            keys = keys[:1]
        footer.append(
            _keys(keys + [("?", tr("ayuda", "help")), ("q", tr("salir", "quit"))], width, styled)
        )
    spare = (
        rows - len(lines) - sum(map(len, blocks)) - len(footer) if interactive else len(blocks) + 1
    )
    between = spare >= len(blocks) - 1
    if between:
        spare -= max(0, len(blocks) - 1)
    if blocks and spare > 0:
        lines.append("")
        spare -= 1
    for index, block in enumerate(blocks):
        if index and between:
            lines.append("")
        lines.extend(block)
    if footer and spare > 0:
        lines.append("")
    return "\n".join(lines + footer)


def _implication(d):
    if len(d.signals) < 3:
        return ""
    category = d.signals[2]
    if category == "resultado formal con argumento":
        return tr(
            "El alcance depende de las hipótesis de la prueba.",
            "The result depends on the assumptions in the proof.",
        )
    if category == "réplica con resultado negativo":
        return tr(
            "Conviene revisar la conclusión del experimento anterior.",
            "The earlier conclusion deserves another look.",
        )
    if category == "primera demostración evaluada":
        return tr(
            "Queda por ver si se sostiene al cambiar las condiciones.",
            "The result may change under different conditions.",
        )
    context = fold(d.passage)
    if re.search(
        r"\b(?:costs?|costos?|energy|energia|memoria|memory|throughput|latencia|latency)\b", context
    ):
        return tr(
            "Para evaluar el ahorro, compará también la calidad y la carga de trabajo.",
            "To judge savings, also check quality and workload.",
        )
    if re.search(r"\b(?:alarms?|alerts?|warning|forecast|alarmas?|alerta|aviso)\b", context):
        return tr(
            "Para decidir si el aviso sirve, importan tanto el margen como las falsas alarmas.",
            "Both lead time and false alarms matter when evaluating a warning.",
        )
    if re.search(r"\b(?:trials?|clinical|pacientes?|patients?)\b", context):
        return tr(
            "Antes de extrapolar, revisá qué casos quedaron fuera del ensayo.",
            "Check which cases were excluded before generalizing.",
        )
    return tr(
        "La diferencia vale para la referencia y las condiciones citadas.",
        "The difference applies to the baseline and conditions in this test.",
    )


def reading_text(summary):
    """Keep precise text for evidence and comparisons that rounding could hide."""
    if summary.get("news") or summary.get("quote_only"):
        return summary["summary"]
    if summary.get("reading"):
        return summary["reading"]
    text = summary.get("summary", "")
    percentages = re.compile(r"(?<![\d.,–-])(\d+(?:[.,]\d+)?)%")
    values = [float(x.replace(",", ".")) for x in percentages.findall(text)]
    if (
        not values
        or len(set(values)) != len(set(map(round, values)))
        or any(0 < v < 1 or v > 99 for v in values)
        or re.search(
            r"(?:<|>|±|menos de|más de|al menos|hasta|como máximo|entre |up to|at least|between|more than|less than|–)",
            text,
        )
    ):
        return text

    def rounded(m):
        value = float(m[1].replace(",", "."))
        return f"{round(value)}%" if value <= 100 else m[0]

    out = percentages.sub(rounded, text)
    if any(not v.is_integer() and v < 100 for v in values):
        out += tr(" (Cifras redondeadas.)", " (Rounded figures.)")
    return out


def detail(card, summary=None, evidence=False):
    d = card.decision
    p = d.primary
    lines = [_label(card), _title(card, summary), ""]
    change = revision_note(card)
    if change and not evidence:
        lines.extend([tr("Qué cambió", "What changed"), change, ""])
    if not evidence and d.status in ("eligible", "weekly"):
        from .projects import project_advice

        if hint := project_advice(p):
            lines.extend([hint, ""])
    if getattr(card, "code_url", ""):
        lines.extend(
            [
                tr("Enlace al código de los autores", "Code link from authors")
                + (" · " + clean(p.version) if p.version else ""),
                tr("Repositorio y reproducción sin verificar", "Repository and reproduction unverified"),
                card.code_url,
                "",
            ]
        )
    elif d.status != "withdrawn" and planned(p):
        lines.extend([tr("Los autores prevén publicar el código", "Authors plan to release code"), ""])
    if evidence:
        original = clean(p.text)
        shown = {clean(lines[1])}
        scope = (
            tr("Texto del canal · puede ser un extracto", "Feed text · may be an excerpt")
            if clean(p.text) and clean(p.text) != clean(p.title)
            else tr("Solo título · sin texto adicional", "Title only · no additional text")
        )
        lines.extend([_link_line(card), clean(p.source + " " + p.version), scope, ""])
        if change:
            prior = card.previous
            lines += [tr("Versión anterior", "Previous version"), clean(prior.title),
                      clean(prior.url), *prior_passages(prior, p), ""]
        if summary:
            if (
                summary.get("summary")
                and reading_text(summary) != summary.get("summary")
                and not summary.get("reading")
            ):
                lines.extend([tr("Cifras originales", "Exact figures"), summary["summary"], ""])
            if summary.get("measure"):
                lines += [
                    tr("Cómo leer la cifra", "How to read the number"),
                    summary["measure"],
                    "",
                ]
            for i, text in enumerate(summary["evidence"]):
                text = clean(text)
                if not text or text in shown:
                    continue
                # News excerpts often repeat the opening of the available feed text.
                if i and summary.get("news") and original.startswith(text):
                    text = original
                    if text in shown:
                        continue
                shown.add(text)
                lines += [
                    (
                        tr("Título", "Title")
                        if not i
                        else (f"Passage {i}" if english() else f"Pasaje {i}")
                    )
                    + " · "
                    + clean(text)
                ]
        if clean(p.title) not in shown:
            lines.append("Original · " + clean(p.title))
        if original and original not in shown:
            lines.append(original)
        lines.append("")
        for item in (i for i in d.members if i != p):
            lines += [
                clean(item.source + " " + item.version)
                + " · "
                + (
                    local_time(item.published_at)
                    if item.published_at
                    else tr("fecha pendiente", "date pending")
                ),
                clean(item.url),
            ]
        return lines
    if card.changed and not change and d.status != "withdrawn":
        lines.append(
            tr(
                "La fuente cambió. Revisá la versión actual en evidencia.",
                "The source changed. Check the latest version under evidence.",
            )
        )
    condition = conditions(p) if d.status != "withdrawn" else None
    if summary and d.status != "withdrawn":
        if summary.get("semantic"):
            lines.extend(
                [
                    tr("Tema sugerido · MiniLM", "Suggested topic · MiniLM"),
                    summary["semantic_action"].capitalize(),
                    summary["semantic_context"],
                    summary["semantic_use"],
                    "",
                ]
            )
        if not condition or condition[1] != reading_text(summary):
            if summary.get("news") or summary.get("quote_only"):
                lines.append("Traducción local de Qwen · sin verificar" if summary.get("translated") else tr("Extracto original", "Original excerpt"))
            if summary.get("purpose_only"):
                lines.append(tr("Qué se investigó", "Research question"))
            elif summary.get("use"):
                lines.append(tr("Qué encontraron", "What changed"))
            lines.extend([reading_text(summary), ""])
        if summary.get("limit") and not summary.get("use") and (
            summary.get("quote_only") or summary.get("news")
        ):
            lines.extend([summary["limit"], ""])
        if summary.get("task"):
            from .practice import chapters

            if marks := chapters(p.text):
                lines.extend([tr("Capítulos de la fuente", "Source chapters"), *marks, ""])
        if summary.get("context"):
            lines.extend([tr("Por qué importa", "Why it matters"), summary["context"], ""])
        if summary.get("use"):
            lines.extend(
                [
                    tr("Para qué podría servir", "Possible use"),
                    summary["use"],
                    "",
                    tr("Hasta dónde llega la prueba", "Study limits"),
                    summary["limit"],
                    "",
                ]
            )
        elif not summary.get("context") and summary.get("extractive"):
            lines.extend([tr("Extracto original", "Original excerpt"), clean(d.passage)])
    elif not condition or condition[1] != clean(d.passage):
        lines.extend([tr("Extracto original", "Original excerpt"), clean(d.passage)])
    if condition:
        heading, quote = condition
        lines.extend([heading, quote])
    lines += [
        "",
        clean(p.source)
        + " · "
        + (local_time(d.published_at) if d.published_at else tr("sin fecha", "undated")),
    ]
    if d.status != "withdrawn":
        if card.reviewed:
            lines.append(
                tr(
                    "Comparación identificada por el modelo local. Contrastala con los pasajes.",
                    "A local model identified this comparison. Check it against the passages.",
                )
            )
        elif len(d.signals) > 2 and not (summary or {}).get("context"):
            lines.append(tr("Respaldo · ", "Supporting evidence · ") + translated(d.signals[2]))
        lines.extend(translated(clean(s)) for s in d.reasons if s.startswith("Límite"))
        if not card.reviewed and d.status in ("follow", "reject") and not d.score:
            lines.extend(map(translated, d.reasons))
        else:
            from .discovery import article

            if not article(d) and not (summary or {}).get("limit") and not any(
                s.startswith("Límite") for s in d.reasons
            ):
                lines.append(
                    tr(
                        "Límite · RADAR no identificó una limitación explícita en el resumen.",
                        "Limit · RADAR found no explicit limitation in the abstract.",
                    )
                )
            if not card.reviewed and not (summary or {}).get("context") and not (summary or {}).get("quote_only") and _implication(d):
                lines.append(tr("Interpretación · ", "Interpretation · ") + _implication(d))
    return lines


def why(db, key, now):
    c = db.get(key)
    d = c.decision
    print(
        (
            f"{key} · Base {translated(STATUS[d.status])} · {d.score} points · rule {c.rule} · {local_time(c.made)}"
            if english()
            else f"{key} · Base {STATUS[d.status]} · {d.score} puntos · regla {c.rule} · {local_time(c.made)}"
        )
    )
    vote = {
        0: tr("sin voto", "no vote"),
        1: tr("útil", "useful"),
        -1: tr("irrelevante", "irrelevant"),
    }[c.vote]
    print((f"Your vote · {vote}" if english() else f"Tu valoración · {vote}"))
    row = db.conn.execute(
        "SELECT preference,topics,policy,review_delta FROM ranking WHERE work=? ORDER BY day DESC LIMIT 1",
        (key,),
    ).fetchone()
    if row:
        delta, labels, policy, review = row
        print(
            (
                f"At selection · affinity {delta:+.2f} · review {review:+d} · {translated(policy)}"
                if english()
                else f"Al asignar el lugar · afinidad {delta:+.2f} · revisión {review:+d} · {policy}"
            )
        )
        if json.loads(labels):
            print(
                tr("Coincidencias al elegir · ", "Topic matches · ")
                + ", ".join(map(translated, json.loads(labels)))
            )
    elif db.conn.execute("SELECT 1 FROM slots WHERE work=?", (key,)).fetchone():
        print(
            tr(
                "Lugar fijado antes de activar la personalización.",
                "Slot assigned before personalization was enabled.",
            )
        )
    elif d.status == "eligible" and db.personalize:
        delta, matching = db.preferences().adjust(c)
        print(
            (
                f"Current affinity · {delta:+.2f} points"
                if english()
                else f"Afinidad actual · {delta:+.2f} puntos"
            )
            + (" · " + ", ".join(map(translated, matching)) if matching else "")
        )
    if c.code_pending:
        print(tr("Vuelve por el anuncio de código", "Back because of the code announcement"), c.code_url)
    elif d.published_at and now - d.published_at > timedelta(hours=72):
        print(tr("Fuera de ventana para nuevos lugares.", "Outside the window for new slots."))
    print(clean(d.primary.title))
    for label, items in (
        (tr("Señales", "Signals"), d.signals),
        (tr("Límites", "Limits"), d.reasons),
    ):
        if items:
            print(label + " · " + " · ".join((translated(clean(t)) for t in items)))
    print(tr("Extracto original · ", "Original excerpt · ") + clean(d.passage))
    for i in d.members:
        print(
            clean(i.source),
            clean(i.version),
            stamp(i.published_at) if i.published_at else tr("sin fecha", "undated"),
            clean(i.url),
        )
    for _, _, related, title in db.related(c):
        print(tr("Antecedente posible ·", "Possible prior work ·"), related, clip(title, 55))
    for row in db.conn.execute(
        "SELECT day,stage,state,effect FROM inference WHERE work=? ORDER BY id DESC LIMIT 6", (key,)
    ):
        print(" · ".join(str(s) for s in row if s))
    for row in db.conn.execute("SELECT day,base,final FROM changes WHERE work=?", (key,)):
        print(
            (
                f"Hybrid {row[0]} · {translated(STATUS[row[1]])} → {translated(row[2])}"
                if english()
                else f"Híbrido {row[0]} · {STATUS[row[1]]} → {row[2]}"
            )
        )
    for row in db.conn.execute(
        """SELECT day, language, entry.key+1, opened FROM front_pages,
           json_each(front_pages.cards) entry WHERE json_extract(entry.value,'$[0]')=?
           ORDER BY front_pages.id DESC LIMIT 10""", (key,)
    ):
        print(
            f"On the {row[1]} front page on {row[0]} in slot {row[2]}"
            if english() else f"Portada {row[1]} del {row[0]} en el lugar {row[2]}"
        )
    for row in db.conn.execute("SELECT day,slot FROM slots WHERE work=?", (key,)):
        print(
            (
                f"Research candidate on {row[0]} at position {row[1]}"
                if english()
                else f"Candidato científico del {row[0]} en la posición {row[1]}"
            )
        )


def stats(db, conf, now):
    print(coverage(db, conf, now))
    if conf.semantic:
        from .semantic import ROOT

        ready = all(
            (ROOT / part).is_file()
            for part in ("env/bin/python", "all-MiniLM-L6-v2.onnx", "all-MiniLM-L6-v2.tok")
        )
        print(
            tr("MiniLM · archivos locales instalados", "MiniLM · local files installed")
            if ready
            else tr(
                "MiniLM · faltan archivos, lectura por reglas",
                "MiniLM · files missing, using rules",
            )
        )
    print(*health_lines(db, conf), sep="\n")
    sql = db.conn.execute
    counts = dict(sql("SELECT status,count(*) FROM works GROUP BY status"))
    print(
        tr("Fuentes con recortes ·", "Sources with notices ·"),
        sum(bool(r.get("warnings")) for k, r in db.health().items() if k in conf.active),
    )
    print(
        tr("\nArchivo ·", "\nArchive ·"),
        sql("SELECT count(*) FROM publications").fetchone()[0],
        tr("publicaciones y versiones ·", "publications and versions ·"),
        sum(counts.values()),
        tr("trabajos", "papers"),
    )
    print(" · ".join(f"{translated(v)} {counts.get(k, 0)}" for k, v in STATUS.items()))
    from .explore import with_week

    today, recap = with_week(db, now, db.listing("today", now), curated=conf.curated, bilingual=conf.bilingual)
    last = db.last_front(now)
    if last is not None:
        recorded = json.loads(last["cards"])
        ids = [k for k, _ in recorded]
        if ids != [c.key for c in today]:
            print(tr("Última portada interactiva", "Last interactive front page"),
                  len(ids), "·", " ".join(ids) or "—")
    print(tr("Portada actual", "Current front page"), len(today), "·",
          len(today) - len(recap), tr("de hoy", "today"), "·",
          len(recap), tr("de la semana", "from this week"))
    print(tr("Marcas de claridad", "Clarity flags"),
          sql("SELECT count(*) FROM clarity").fetchone()[0])
    if today:
        print(tr("Identificadores de hoy para radar why", "Today's IDs for radar why"))
        for card in today:
            print(card.key, clip(card.decision.primary.title, 63))
    useful, votes, rated, read = sql(
        "SELECT sum(vote=1),sum(vote<>0),sum(read AND vote<>0),sum(read) FROM works"
    ).fetchone()
    print(
        (
            f"Useful {useful}/{votes} votes · rated reads {rated}/{read}"
            if english()
            else f"Útiles {useful}/{votes} votos · lecturas evaluadas {rated}/{read}"
        )
        if votes
        else tr("Votos · Sin datos", "Votes · No data")
    )
    prefs = db.preferences()
    if not db.personalize:
        print(tr("Personalización desactivada", "Personalization disabled"))
    else:
        print(
            (
                f"\nLocal affinity · {len(prefs.voted)}/{votes or 0} votes with recognized topics"
                if english()
                else f"\nAfinidad local · {len(prefs.voted)}/{votes or 0} votos con tema reconocido"
            )
        )
        for label, value in prefs.scores():
            print(f"  {value:+.2f}  {translated(label)}")
    from .inference import report

    print(tr("\nInferencia local · ", "\nLocal inference · ") + translated(conf.policy))
    reports = list(report(db))
    if not reports:
        print(tr("Sin llamadas · 0 tokens de inferencia", "No calls · 0 inference tokens"))
    for row in reports:
        print(
            (
                f"{row['day']} · {translated(row['stage'])} · {row['calls']} attempts · {row['hits']} cache hits · {row['failures']} failures · {row['skipped']} skipped"
                if english()
                else f"{row['day']} · {row['stage']} · {row['calls']} intentos · {row['hits']} de caché · {row['failures']} fallos · {row['skipped']} sin procesar"
            )
        )
        obs = row["observed"] if row["observed"] is not None else tr("sin datos", "unmeasured")
        print(
            (
                f"  Observed tokens {obs} · {row['unknown']} unmeasured · estimated input bound {row['estimate_limit']}"
                if english()
                else f"  Tokens observados {obs} · {row['unknown']} sin medición · cota estimada de entrada {row['estimate_limit']}"
            )
        )
        print(
            tr("  Latencia media", "  Mean latency"),
            str(row["mean_ms"]) + " ms"
            if row["mean_ms"] is not None
            else tr("desconocida", "unknown"),
        )
    for (
        state,
        count,
    ) in sql("""SELECT state,count(*) FROM inference WHERE state NOT IN ('ok','caché')
                              GROUP BY state"""):
        print(f"  {translated(state)} · {count}")
    measured = sum(r["observed"] or 0 for r in reports)
    known = not any(r["unknown"] for r in reports)
    print(
        tr("Tokens por útil · ", "Tokens per useful vote · ")
        + (
            f"{measured}/{useful} = {measured / useful:.1f}"
            if useful and known
            else tr("Sin datos", "No data")
        )
    )
    for title, condition in (
        (tr("Cerca del corte", "Near the cutoff"), "status='follow'"),
        (tr("Muestra de descartes", "Sample exclusions"), "status='reject'"),
    ):
        print("\n" + title)
        order = "position" if "follow" in condition else "random()"
        rows = sql(
            f"SELECT key FROM works WHERE {condition} AND published>=? ORDER BY {order} LIMIT 4",
            (stamp(now - timedelta(days=7)),),
        )
        for row in rows:
            print(row[0], clip(db.get(row[0]).decision.primary.title, 63))


def _empty(mode, header):
    if mode != "today":
        return tr("Todavía no hay fichas en esta vista.", "No stories in this view yet.")
    if any(s in header for s in ["Sin actualización", "Cobertura parcial", "Caché"]):
        return tr(
            "Sin fichas nuevas disponibles. Revisá radar stats o probá radar demo.",
            "No new stories. Check radar stats or try radar demo.",
        )
    return tr(
        "Ningún hallazgo superó el filtro en las fuentes revisadas",
        "No findings passed the editorial filter in the sources checked.",
    )


def empty_edition(db, conf, now, *, interactive):
    """Only offer another language if it actually has a qualifying edition."""
    from .explore import with_week
    from .i18n import using

    weekly = db.listing("week", now)
    if not weekly:
        return tr(
            "Sin noticias disponibles. Revisá los canales con radar stats o probá radar demo.",
            "No stories available. Check radar stats or try radar demo.",
        )
    target = "es" if english() else "en"
    with using(target):
        other, _ = with_week(db, now, db.listing("today", now), curated=conf.curated, bilingual=conf.bilingual)
    archive = "Tab → 2" if interactive else "radar week"
    if other:
        return tr(
            f"Sin selección en castellano. En inglés hay {len(other)}. Abrí radar --lang en o consultá la semana con {archive}.",
            f"No English picks. Spanish picks available ({len(other)}). Run radar --lang es or browse the week with {archive}.",
        )
    return tr(
        f"Ninguna noticia pasó el filtro de portada. Consultá la semana con {archive}.",
        f"No stories met the front-page criteria. Browse the week with {archive}.",
    )


def show(
    db, conf, mode, now, interactive, offline, demo, *, links=None, export=None, include_text=False
):
    if interactive:
        from .terminal import run

        return run(db, conf, mode, now, offline, demo)
    cards = db.listing(mode, now)
    recap = set()
    if mode == "today" and (not demo or conf.curated):
        from .explore import with_week

        cards, recap = with_week(db, now, cards, curated=conf.curated, bilingual=conf.bilingual)
    if mode == "today" and not (offline or demo or export or links == "only") and conf.qwen:
        from .translation import schedule

        schedule(db, conf, cards)
    if links == "only":
        for card in cards:
            if url := original_url(card):
                print(url)
        return 0
    header = (
        tr("RADAR    DEMO · datos ficticios    ", "RADAR    DEMO · fictional data    ")
        + local_time(now)
        if demo
        else "RADAR    " + coverage(db, conf, now)
    )
    if mode != "today":
        header = translated(VIEWS[mode]) + "    " + coverage(db, conf, now)
    empty = _empty(mode, header)

    def summaries(group):
        db.prepare([c.decision for c in group], conf.semantic and not offline and not demo)

        if conf.on_demand:
            return [db.reading(c.decision) for c in group]
        return [db.summary(c.decision, conf) or db.reading(c.decision) for c in group]

    if export:
        from .exports import render

        print(render(cards, summaries(cards), mode, demo, recap, export, include_text))
        return 0

    if not cards and mode == "today" and not demo:
        empty = empty_edition(db, conf, now, interactive=False)
    print(
        front(
            cards,
            summaries(cards),
            header,
            shutil.get_terminal_size().columns,
            empty=empty,
            recap=recap,
            tiered=mode == "today" and conf.curated,
            include_links=links == "inline",
        )
    )
    return 0
