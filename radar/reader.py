"""One-column, plain text reader. Only the interactive loop emits terminal controls."""

import json
import re
import shutil
import textwrap
import unicodedata
from datetime import timedelta

from .archive import stamp
from .core import DAILY_LIMIT, clean, fold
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
    if card.reviewed:
        return KIND[d.primary.kind] + " · revisión local · sin réplica"
    if d.status == "withdrawn":
        return "Retirado · resultado invalidado"
    if d.primary.kind == "preprint":
        return "preprint · resultado preliminar"
    return KIND[d.primary.kind] + " · sin réplica confirmada"


def _title(card, summary):
    if card.decision.status == "withdrawn":
        return "Trabajo retirado · consultá el aviso"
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
    if cards and all(c.read for c in cards):
        notes.append("Edición leída")
    if raw and cards:
        notes.append("Extracto original")
    if notes:
        lines.append(_style(clip(" · ".join(notes), width), "2", styled))
    blocks = []
    for n, (card, summary) in enumerate(zip(cards, summaries, strict=True)):
        d = card.decision
        flags = ("Leído · " if card.read else "") + ("Guardado · " if card.saved else "")
        if card.changed:
            flags += "Actualizado · "
        passage = reading_text(summary) if summary else _focus(d.passage, width - 5)
        passage = clean(re.sub(r"https?://\S+", "…", passage))
        if not raw and not summary:
            passage = "Extracto original · " + passage
        if d.status == "withdrawn":
            passage = "La fuente retiró el resultado. Abrí la ficha para leer el aviso."
        number = str(n + 1)
        prefix = ("› " if cursor == n else "  ") + number + "  "
        indent = " " * len(prefix)
        available = max(1, width - len(indent))
        headline = clean(_title(card, summary))
        src = clean(d.primary.source)
        meta = f"{clip(src.split(',')[0], 22)} · {_label(card)}"
        if not interactive:
            meta = meta.replace("preprint · resultado preliminar", "estudio preliminar")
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
        if card.key in recap and (not n or cards[n - 1].key not in recap):
            block.insert(0, "De la semana")
        block.extend(
            indent + clip(part, available) for part in _wrap_preview(passage, min(available, 94))
        )
        if not interactive and summary and summary.get("semantic"):
            block.extend(
                indent + t
                for t in textwrap.wrap("Tema sugerido · " + summary["semantic_action"], available)
            )
        if not interactive and summary and summary.get("use") and d.status != "withdrawn":
            for field in ("context", "use", "limit"):
                block.extend(
                    indent + clip(t, available)
                    for t in textwrap.wrap(clean(summary[field]), available)
                )
        if not shared:
            block.append(indent + _style(clip(meta, available), "2", styled))
        blocks.append(block)
    if not cards:
        lines += ["", clip(empty, width)]
    footer = []
    if interactive:
        if message or page:
            footer.append(clip(message or page, width))
        keys = [("1–9 y 0", "leer"), ("g", "guardar"), ("o", "original")] if cards else []
        if width < 54 and keys:
            keys = keys[:1]
        footer.append(_keys(keys + [("?", "ayuda"), ("q", "salir")], width, styled))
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
        return "El alcance depende de las hipótesis de la prueba."
    if category == "réplica con resultado negativo":
        return "Conviene revisar la conclusión del experimento anterior."
    if category == "primera demostración evaluada":
        return "Queda por ver si se sostiene al cambiar las condiciones."
    context = fold(d.passage)
    if re.search(
        r"\b(?:costs?|costos?|energy|energia|memoria|memory|throughput|latencia|latency)\b", context
    ):
        return "Para evaluar el ahorro, compará también la calidad y la carga de trabajo."
    if re.search(r"\b(?:alarms?|alerts?|warning|forecast|alarmas?|alerta|aviso)\b", context):
        return "Para decidir si el aviso sirve, importan tanto el margen como las falsas alarmas."
    if re.search(r"\b(?:trials?|clinical|pacientes?|patients?)\b", context):
        return "Antes de extrapolar, revisá qué casos quedaron fuera del ensayo."
    return "La diferencia vale para la referencia y las condiciones citadas."


def reading_text(summary):
    """Keep precise text for evidence and comparisons that rounding could hide."""
    if summary.get("reading"):
        return summary["reading"]
    text = summary.get("summary", "")
    percentages = re.compile(r"(?<![\d.,–-])(\d+(?:,\d+)?)%")
    values = [float(x.replace(",", ".")) for x in percentages.findall(text)]
    if (
        not values
        or len(set(values)) != len(set(map(round, values)))
        or any(0 < v < 1 or v > 99 for v in values)
        or re.search(r"(?:<|>|±|menos de|más de|al menos|hasta|como máximo|entre |–)", text)
    ):
        return text

    def rounded(m):
        value = float(m[1].replace(",", "."))
        return f"{round(value)}%" if value <= 100 else m[0]

    out = percentages.sub(rounded, text)
    if any(not v.is_integer() and v < 100 for v in values):
        out += " (Cifras redondeadas.)"
    return out


def detail(card, summary=None, evidence=False):
    d = card.decision
    p = d.primary
    lines = [_label(card), _title(card, summary), ""]
    if evidence:
        lines.extend([clean(p.url), clean(p.source + " " + p.version), ""])
        if summary:
            if (
                summary.get("summary")
                and reading_text(summary) != summary.get("summary")
                and not summary.get("reading")
            ):
                lines.extend(["Cifras originales", summary["summary"], ""])
            if summary.get("measure"):
                lines += ["Cómo leer la cifra", summary["measure"], ""]
            for i, text in enumerate(summary["evidence"]):
                lines += [("Título" if not i else f"Pasaje {i}") + " · " + clean(text)]
        lines += ["Original · " + clean(p.title), clean(p.text), ""]
        for item in (i for i in d.members if i != p):
            lines += [
                clean(item.source + " " + item.version)
                + " · "
                + (local_time(item.published_at) if item.published_at else "fecha pendiente"),
                clean(item.url),
            ]
        return lines
    if card.changed:
        lines.append("La fuente cambió. Revisá la versión actual en evidencia.")
    if summary and d.status != "withdrawn":
        if summary.get("semantic"):
            lines.extend(
                [
                    "Tema sugerido · MiniLM",
                    summary["semantic_action"].capitalize(),
                    summary["semantic_context"],
                    summary["semantic_use"],
                    "",
                ]
            )
        if summary.get("purpose_only"):
            lines.append("Qué se investigó")
        elif summary.get("use"):
            lines.append("Qué encontraron")
        lines.extend([reading_text(summary), ""])
        if summary.get("context"):
            lines.extend(["Por qué importa", summary["context"], ""])
        if summary.get("use"):
            lines.extend(
                [
                    "Para qué podría servir",
                    summary["use"],
                    "",
                    "Hasta dónde llega la prueba",
                    summary["limit"],
                    "",
                ]
            )
        elif not summary.get("context") and summary.get("extractive"):
            lines.extend(["Extracto original", clean(d.passage)])
    else:
        lines.extend(["Extracto original", clean(d.passage)])
    lines += [
        "",
        clean(p.source) + " · " + (local_time(d.published_at) if d.published_at else "sin fecha"),
    ]
    if d.status != "withdrawn":
        if card.reviewed:
            lines.append(
                "Comparación identificada por el modelo local. Contrastala con los pasajes."
            )
        elif len(d.signals) > 2 and not (summary or {}).get("context"):
            lines.append("Respaldo · " + d.signals[2])
        lines.extend(clean(s) for s in d.reasons if s.startswith("Límite"))
        if not card.reviewed and d.status in ("follow", "reject") and not d.score:
            lines.extend(d.reasons)
        else:
            if not (summary or {}).get("limit") and not any(
                s.startswith("Límite") for s in d.reasons
            ):
                lines.append("Límite · RADAR no identificó una limitación explícita en el resumen.")
            if not card.reviewed and not (summary or {}).get("context") and _implication(d):
                lines.append("Interpretación · " + _implication(d))
    return lines


def why(db, key, now):
    c = db.get(key)
    d = c.decision
    print(
        f"{key} · Base {STATUS[d.status]} · {d.score} puntos · regla {c.rule} · {local_time(c.made)}"
    )
    vote = {0: "sin voto", 1: "útil", -1: "irrelevante"}[c.vote]
    print(f"Tu valoración · {vote}")
    row = db.conn.execute(
        "SELECT preference,topics,policy,review_delta FROM ranking WHERE work=? ORDER BY day DESC LIMIT 1",
        (key,),
    ).fetchone()
    if row:
        delta, labels, policy, review = row
        print(f"Al asignar el lugar · afinidad {delta:+.2f} · revisión {review:+d} · {policy}")
        if json.loads(labels):
            print("Coincidencias al elegir · " + ", ".join(json.loads(labels)))
    elif db.conn.execute("SELECT 1 FROM slots WHERE work=?", (key,)).fetchone():
        print("Lugar fijado antes de activar la personalización.")
    elif d.status == "eligible" and db.personalize:
        delta, matching = db.preferences().adjust(c)
        print(
            f"Afinidad actual · {delta:+.2f} puntos"
            + (" · " + ", ".join(matching) if matching else "")
        )
    if d.published_at and now - d.published_at > timedelta(hours=72):
        print("Fuera de ventana para nuevos lugares.")
    print(clean(d.primary.title))
    for label, items in (("Señales", d.signals), ("Límites", d.reasons)):
        if items:
            print(label + " · " + " · ".join(map(clean, items)))
    print("Extracto original · " + clean(d.passage))
    for i in d.members:
        print(
            clean(i.source),
            clean(i.version),
            stamp(i.published_at) if i.published_at else "sin fecha",
            clean(i.url),
        )
    for _, _, related, title in db.related(c):
        print("Antecedente posible ·", related, clip(title, 55))
    for row in db.conn.execute(
        "SELECT day,stage,state,effect FROM inference WHERE work=? ORDER BY id DESC LIMIT 6", (key,)
    ):
        print(" · ".join(str(s) for s in row if s))
    for row in db.conn.execute("SELECT day,base,final FROM changes WHERE work=?", (key,)):
        print(f"Híbrido {row[0]} · {STATUS[row[1]]} → {row[2]}")
    for row in db.conn.execute("SELECT day,slot FROM slots WHERE work=?", (key,)):
        print(f"Presentado el {row[0]} en el lugar {row[1]}")


def stats(db, conf, now):
    print(coverage(db, conf, now))
    if conf.semantic:
        from .semantic import ROOT

        ready = all(
            (ROOT / part).is_file()
            for part in ("env/bin/python", "all-MiniLM-L6-v2.onnx", "all-MiniLM-L6-v2.tok")
        )
        print(
            "MiniLM · archivos locales instalados"
            if ready
            else "MiniLM · faltan archivos, lectura por reglas"
        )
    print(*health_lines(db, conf), sep="\n")
    sql = db.conn.execute
    counts = dict(sql("SELECT status,count(*) FROM works GROUP BY status"))
    print(
        "Fuentes con recortes ·",
        sum(bool(r.get("warnings")) for k, r in db.health().items() if k in conf.active),
    )
    print(
        "\nArchivo ·",
        sql("SELECT count(*) FROM publications").fetchone()[0],
        "publicaciones y versiones ·",
        sum(counts.values()),
        "trabajos",
    )
    print(" · ".join(f"{v} {counts.get(k, 0)}" for k, v in STATUS.items()))
    today = db.listing("today", now)
    from .archive import local_day

    remaining = sql(
        """SELECT count(*) FROM works WHERE status='eligible' AND published BETWEEN ? AND ?
        AND NOT EXISTS (SELECT 1 FROM slots WHERE work=key)""",
        (stamp(now - timedelta(hours=72)), stamp(now)),
    ).fetchone()[0]
    ranked = db.ranked(now)
    unclear = remaining - len(ranked)
    remaining = len(ranked)
    fixed = sql("SELECT count(*) FROM slots WHERE day=?", (local_day(now),)).fetchone()[0]
    print(
        f"Hoy · {fixed} fijos · {len(today) - fixed} disponibles · {max(0, remaining + fixed - DAILY_LIMIT)} aptos sin cupo"
    )
    print(
        f"En revisión editorial · {unclear} sin redacción suficiente · {sql('SELECT count(*) FROM clarity').fetchone()[0]} marcas de claridad"
    )
    if today:
        print("Identificadores de hoy para radar why")
        for card in today:
            print(card.key, clip(card.decision.primary.title, 63))
    useful, votes, rated, read = sql(
        "SELECT sum(vote=1),sum(vote<>0),sum(read AND vote<>0),sum(read) FROM works"
    ).fetchone()
    print(
        f"Útiles {useful}/{votes} votos · lecturas evaluadas {rated}/{read}"
        if votes
        else "Votos · Sin datos"
    )
    prefs = db.preferences()
    if not db.personalize:
        print("Personalización desactivada")
    else:
        print(f"\nAfinidad local · {len(prefs.voted)}/{votes or 0} votos con tema reconocido")
        for label, value in prefs.scores():
            print(f"  {value:+.2f}  {label}")
    from .inference import report

    print("\nInferencia local · " + conf.policy)
    reports = list(report(db))
    if not reports:
        print("Sin llamadas · 0 tokens de inferencia")
    for row in reports:
        print(
            f"{row['day']} · {row['stage']} · {row['calls']} intentos · {row['hits']} de caché · {row['failures']} fallos · {row['skipped']} sin procesar"
        )
        obs = row["observed"] if row["observed"] is not None else "sin datos"
        print(
            f"  Tokens observados {obs} · {row['unknown']} sin medición · cota estimada de entrada {row['estimate_limit']}"
        )
        print(
            "  Latencia media",
            str(row["mean_ms"]) + " ms" if row["mean_ms"] is not None else "desconocida",
        )
    for (
        state,
        count,
    ) in sql("""SELECT state,count(*) FROM inference WHERE state NOT IN ('ok','caché')
                              GROUP BY state"""):
        print(f"  {state} · {count}")
    measured = sum(r["observed"] or 0 for r in reports)
    known = not any(r["unknown"] for r in reports)
    print(
        "Tokens por útil · "
        + (f"{measured}/{useful} = {measured / useful:.1f}" if useful and known else "Sin datos")
    )
    outside = ranked if remaining + fixed > DAILY_LIMIT else []
    if outside:
        print("\nAptos sin cupo · recuperables con radar week")
        for c, _, _, _ in outside[DAILY_LIMIT - fixed : DAILY_LIMIT + 4 - fixed]:
            print(c.key, clip(c.decision.primary.title, 63))
    for title, condition in (
        ("Cerca del corte", "status='follow'"),
        ("Muestra de descartes", "status='reject'"),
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
        return "Todavía no hay fichas en esta vista."
    if any(s in header for s in ["Sin actualización", "Cobertura parcial", "Caché"]):
        return "Sin fichas nuevas disponibles. Revisá radar stats o probá radar demo."
    return "Ningún hallazgo superó el filtro en las fuentes revisadas"


def show(db, conf, mode, now, interactive, offline, demo):
    if interactive:
        from .terminal import run

        return run(db, conf, mode, now, offline, demo)
    cards = db.listing(mode, now)
    recap = set()
    if mode == "today" and not demo:
        from .explore import with_week

        cards, recap = with_week(db, now, cards)
    header = (
        "RADAR    DEMO · datos ficticios    " + local_time(now)
        if demo
        else "RADAR    " + coverage(db, conf, now)
    )
    if mode != "today":
        header = VIEWS[mode] + "    " + coverage(db, conf, now)
    empty = _empty(mode, header)

    def summaries(group):
        db.prepare([c.decision for c in group], conf.semantic and not offline and not demo)

        if conf.on_demand:
            return [db.reading(c.decision) for c in group]
        return [db.summary(c.decision, conf) or db.reading(c.decision) for c in group]

    if (
        not cards
        and mode == "today"
        and db.conn.execute(
            "SELECT 1 FROM works WHERE status='eligible' AND published BETWEEN ? AND ? LIMIT 1",
            (stamp(now - timedelta(hours=72)), stamp(now)),
        ).fetchone()
    ):
        empty = "Ya viste los hallazgos vigentes. Podés recuperarlos con radar week."
    print(
        front(
            cards,
            summaries(cards),
            header,
            shutil.get_terminal_size().columns,
            empty=empty,
            recap=recap,
        )
    )
    return 0
