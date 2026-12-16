"""Monochrome interactive edition. Return complete frames, without terminal I/O."""

import re
import textwrap
import unicodedata

from .core import clean, fold
from .i18n import english, tr
from .i18n import label as translated
from .preferences import topics
from .reader import _focus, _label, _style, _title, clip, detail, reading_text

SECTIONS = {
    "today": "Hoy",
    "week": "Últimos siete días",
    "saved": "Guardados",
    "follow": "En seguimiento",
    "profile": "Mis preferencias",
}


def fit(text, width):
    # Preserve layout spaces only in trusted interface copy.
    return text if len(text) <= width else clip(text, width)


def profile(db, options):
    prefs = db.preferences()
    votes = db.conn.execute("SELECT count(*) FROM works WHERE vote<>0").fetchone()[0]
    lines = [tr("Lectura", "Reading"), ""]
    yes = tr("sí", "yes")
    for key, label, value in (
        ("a", tr("Avisos de hallazgos afines", "Alerts for matching stories"), options.alerts),
        ("r", tr("Actualizar mientras leo", "Refresh while reading"), options.auto),
        ("c", tr("Título original en portada", "Original title on front page"), options.context),
    ):
        lines.append(f"{key}   {label:<29} {yes if value else 'no'}")
    lines += [
        "",
        (f"My topics · {votes} local votes" if english() else f"Mis temas · {votes} votos locales"),
    ]
    if not db.personalize:
        lines.append(
            tr(
                "Personalización desactivada en config.toml",
                "Personalization disabled in config.toml",
            )
        )
    elif not prefs.voted:
        lines.append(
            tr(
                "Votá con + o − para orientar las próximas ediciones.",
                "Vote with + or − to shape future editions.",
            )
        )
    else:
        lines.append("")
        for label, value in prefs.scores():
            lines.append(f"{value:+.2f}   {translated(label)}")
        lines += [
            "",
            tr(
                "Un valor positivo da más prioridad al tema. Uno negativo la reduce.",
                "Positive scores raise a topic's priority. Negative scores lower it.",
            ),
        ]
    lines += [
        "",
        tr(
            "Tus votos quedan en este equipo. Los cambios se aplican a los próximos lugares libres.",
            "Votes stay on this device. Changes apply to the next available slots.",
        ),
    ]
    return lines


def page_size(rows):
    return min(10, max(1, rows - 13))


def cells(text):
    return sum(
        0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
        for c in text
    )


def pair(left, right, width, styled, left_code="", right_code="2"):
    gap = width - cells(left) - cells(right)
    if gap < 1:
        return _style(fit(left, width), left_code, styled and left_code)
    return (
        _style(left, left_code, styled and left_code)
        + " " * gap
        + _style(right, right_code, styled and right_code)
    )


def _proof(d):
    # Only use direct evidence. A second source is not a replication.
    if d.status == "withdrawn" or d.primary.kind == "news":
        return "—"
    text = fold(d.passage)
    if re.search(r"\b(?:not|never|without|future work|planned|proposed trial)\b", text):
        return "—"
    signals = set(d.signals)
    if re.search(
        r"\b(?:independently replicated|independent replication confirmed)\b", text
    ) and not re.search(r"\b(?:not|failed|never|could)\b", text):
        return "Replicada"
    kinds = [
        label
        for pattern, label in (
            (
                r"\b(?:simulated (?:tasks?|trials?|scenarios?)|in (?:a |the )?simulations?|in silico|en (?:una )?simulacion|in (?:a |the )?simulator)\b",
                "Simulación",
            ),
            (
                r"\b(?:field (?:trial|test)s?|tested in the field|ensayos? de campo|pruebas? de campo)\b",
                "Campo",
            ),
            (
                r"\b(?:lab(?:oratory)? (?:experiments?|tests?)|in the lab(?:oratory)?|en laboratorio)\b",
                "Laboratorio",
            ),
        )
        if re.search(pattern, text)
    ]
    if (
        not kinds
        and "prueba física o ensayo identificado" in signals
        and re.search(r"\bwe (?:cast|fabricated|manufactured|built and tested)\b", text)
    ):
        return "Física"
    if kinds:
        return kinds[0] if len(kinds) == 1 else "—"
    # Evaluation context sometimes appears immediately before the cited result.
    start = d.primary.text.find(d.passage)
    prior = fold(d.primary.text[:start]).strip() if start > 0 else ""
    surrounding = prior.rsplit(". ", 1)[-1:]
    context = " ".join([*surrounding, text])
    if re.search(r"\b(?:not|never|planned|without)\b", context):
        return "—"
    if re.search(r"\b(?:in silico|simulation|simulated)\b", fold(d.primary.title)):
        return "Simulación"
    if re.search(
        r"\b(?:we (?:test|evaluate)\w* [^.]{0,90} on (?:a |an )?[^.]{0,30}(?:cluster|devices?|phones?)|on-device tests?)\b",
        context,
    ):
        return "En equipos"
    if re.search(r"\b(?:datasets?|test sets?|benchmarks?|scored blind)\b", context):
        return "Datos"
    return "—"


def _topic(item):
    name = next(iter(topics(item)), "")
    if re.search(
        r"\b(?:crystalline materials|materials editing|crystals|alloys|steels)\b", fold(item.title)
    ):
        return "Materiales"
    aliases = {
        "Ciencias de la Tierra": "Geología",
        "Eficiencia de cómputo": "Cómputo",
        "Aprendizaje por refuerzo": "Aprendizaje",
        "Agentes y automatización": "Agentes",
        "Interacción entre agentes": "Agentes",
        "Conducción autónoma": "Conducción",
        "Biología y química": "Biociencias",
    }
    if not name:
        title = fold(item.title)
        if "language model" in title:
            return "Lenguaje"
        if "crowd" in title:
            return "Multitudes"
    return aliases.get(name, name) or "—"


def _headline(card, info):
    d = card.decision
    title = clean(_title(card, info))
    if not info or d.status == "withdrawn" or info.get("uncertain") or info.get("purpose_only"):
        return title
    if info.get("headline"):
        return clean(info["headline"])
    if english():
        if (info.get("family") or "?" in title) and (finding := reading_text(info)):
            return re.split(r"(?<=[.!?])\s+", clean(finding))[0].rstrip(".")
        return title
    if " · " in title:
        subject, claim = title.split(" · ", 1)
        if not subject.startswith(("Una ", "Un ", "El ", "La ")):
            title = claim[0].upper() + claim[1:] if claim else subject
    if (
        "¿" in title
        or title.startswith(("Cómo ", "Qué ", "Evaluación de ", "Diseño de "))
        or (
            info.get("family")
            and not re.search(r"\b(?:logró|mejoró|bajó|subió|redujo|acertó|pasó)\b", title)
        )
    ):
        result = reading_text(info)
        if result:
            return re.split(r"(?<=[.!?])\s+", clean(result))[0].rstrip(".")
    return title


def _cell(value, width):
    text = clip(value, width)
    return text + " " * max(0, width - cells(text))


def _paragraph(text, width):
    """Balance short blocks without adding rows or splitting a number."""
    lines = textwrap.wrap(text, width, break_on_hyphens=False)
    if 2 <= len(lines) <= 4 and len(lines[-1]) < width // 3:
        for measure in range(max(width * 2 // 3, len(text) // len(lines)), width):
            candidate = textwrap.wrap(text, measure, break_on_hyphens=False, break_long_words=False)
            if len(candidate) == len(lines) and max(map(cells, candidate)) <= width:
                return candidate
    return lines


def _anchor(card, info, index, total, width, styled):
    position = f"{index + 1:02} / {total:02}"
    if info.get("news") and card.decision.published_at:
        from .sync import local_time

        day = local_time(card.decision.published_at).split(" · ")[0]
        title = " · ".join([clean(card.decision.primary.source), day, _label(card)])
        return pair(title, position, width, styled, "38;5;250", "1;33")
    original = clean(card.decision.primary.title)
    title = clip(original, width - len(position) - 6) if original != _headline(card, info) else ""
    return pair(title, position, width, styled, "38;5;249", "1;33")


def _columns(fields, width, styled):
    """Keep the entire preview together or fall back to compact reading."""
    lines = []
    seen = set()
    for label, value in fields:
        if not value or value in seen:
            continue
        seen.add(value)
        lines.append("")
        for i, line in enumerate(_paragraph(clean(value), min(76, width - 22))):
            caption = label if not i else ""
            lines.append(
                _style(
                    f"{caption:<16}", "1;33" if label in ("Hallazgo", "Finding", "En breve", "In brief") else "0", styled
                )
                + "    "
                + _style(line, "1" if label in ("Hallazgo", "Finding") else "0", styled)
            )
    return lines


def cover(
    group,
    briefs,
    mode,
    idx,
    total,
    header,
    width,
    rows,
    styled,
    message,
    empty,
    context,
    recap=(),
    label="",
    date="",
    updating=False,
):
    # A page is measured once, independently of the selected story.
    margin = max(0, (width - 112) // 2)
    width = min(width, 112)
    spacious = width >= 88 and rows >= 34
    gutter = 8 if spacious else 5
    start = idx - idx % page_size(rows)
    focus = idx - start
    wide = width >= 62
    roomy = rows >= 21
    status = clean(header).replace(tr("fuentes", "sources"), tr("canales", "channels"))
    if date and wide:
        status = status.replace(" ".join(date.split()[1:3]).rstrip(",") + " · ", "")
    status = re.sub(r"(\d\d:\d\d) (?!·)", r"\1 · ", status)
    if updating and mode == "today" and group:
        status = tr("Actualizando la edición…", "Refreshing your edition…")
    if not wide:
        status = (
            status.replace(tr("Actualizado ", "Updated "), "")
            .replace(tr("con avisos", "with notices"), tr("avisos", "notices"))
            .replace(tr("Cobertura parcial", "Partial coverage"), tr("Parcial", "Partial"))
            .replace(tr(" canales", " channels"), "")
        )
    name = "RADAR / " + translated(SECTIONS[mode])
    if cells(name) + cells(status) + 1 > width:
        name = "RADAR"
    if date and cells(name) + cells(date) + cells(status) + 6 < width:
        name += "    " + date
    top = (
        pair(name, status, width, styled, "", "0")
        if cells(name) + cells(status) < width
        else clip(status, width)
    )
    lines = [top.replace("RADAR", _style("RADAR", "1;33", styled), 1)]
    if spacious:
        lines.insert(0, "")
        lines.append(_style("━" * 5, "33", styled) + _style("─" * (width - 5), "2", styled))
    if roomy:
        lines.append("")
    weekly = len(recap)
    daily = total - weekly
    section = f"{translated(SECTIONS[mode])} · {total}"
    if mode == "today":
        section = (f"Today · {daily} " if english() else f"Hoy · {daily} ") + (
            tr("nuevo", "new") if daily == 1 else tr("nuevos", "new")
        )
        if weekly and not daily:
            section = f"This week · {weekly}" if english() else f"De la semana · {weekly}"

        if updating:
            section += tr(" · selección provisional", " · provisional selection")
    if label:
        section += " · " + label
    elif group and all(c.read and not c.code_pending for c in group):
        section += " · " + (
            tr("Edición leída", "Edition read")
            if total == len(group)
            else tr("Página leída", "Page read")
        )
    if mode == "follow":
        section += tr(" · en revisión", " · under review")
    boundary = next((n for n, c in enumerate(group) if c.key in recap), None)
    split = boundary is not None and weekly != total
    columns = width >= 74 and bool(group)
    news = any(b and b.get("news") for b in briefs)
    topic_width = (12 if width >= 100 else 0) if news else (16 if width >= 96 else 12)
    last_width = 16 if news else 11
    metadata = last_width + 3 + (topic_width + 3 if topic_width else 0)
    title_width = width - gutter - (metadata if columns else 0)

    def metadata_line(topic, value):
        left = "   " + _cell(topic, topic_width) if topic_width else ""
        return left + "   " + _cell(value, last_width)

    def heading(name, first=True):
        label_width = title_width if first else width - gutter
        line = " " * gutter + _cell(name, max(1, label_width))
        if first and columns:
            line += metadata_line(
                tr("Tema", "Topic"), tr("Fuente", "Source") if news else tr("Prueba", "Test")
            )
        lines.append(_style(line.rstrip(), "1", styled))

    if boundary != 0 or not split:
        heading(section)
    for n, (card, brief) in enumerate(zip(group, briefs, strict=True)):
        if n == boundary and split:
            if spacious and n:
                lines.append("")
            heading(
                (f"This week · {weekly}" if english() else f"De la semana · {weekly}"), first=n == 0
            )
        active = n == focus
        prefix = ("›" if active else " ") + f"{n + 1:02}"
        mark = {1: "+", -1: "−", 0: ""}[card.vote] or (
            "*" if card.saved else "·" if card.read else ""
        )
        pad = "  " if spacious else ""
        prefix += pad
        gap = pad or " "
        notice = tr("Código disponible · ", "Code available · ") if card.code_pending else ""
        title = _cell(notice + _headline(card, brief), title_width)
        right = ""
        if columns:
            item = card.decision.primary
            right = metadata_line(
                translated(_topic(item)),
                clean(item.source) if news else translated(_proof(card.decision)),
            )
        if active:
            line = prefix + (mark or " ") + gap + title + right
            lines.append(_style(line, "48;5;236;38;5;255;1", styled))
        else:
            lines.append(
                _style(prefix, "38;5;249", styled)
                + _style(mark or " ", "1;33" if card.vote else "1", styled)
                + gap
                + _style(title, "38;5;248", styled and card.read)
                + _style(right, "38;5;250", styled)
            )
    if spacious:
        lines.append("")
    lines.append(_style("─" * width, "2", styled))
    if group:
        card = group[focus]
        d = card.decision
        info = briefs[focus] or {}
        indent = "    " if wide else ""
        body = min(84, width - len(indent))
        text = reading_text(info) or tr("Extracto original · ", "Original excerpt · ") + _focus(
            d.passage
        )
        caution = info.get("limit", "")
        if d.status == "withdrawn":
            text = tr(
                "La fuente retiró este resultado. Abrí la ficha para consultar el aviso.",
                "The source withdrew this finding. Open the story for details.",
            )
            caution = ""
        elif not caution:
            caution = next((x.partition(" · ")[2] for x in d.reasons if x.startswith("Límite")), "")
        src = clean(d.primary.source).split(",")[0]
        kind = _label(card).split(" · ")[0]
        if kind == "preprint":
            kind = tr("estudio preliminar", "preliminary study")
        flags = [
            s
            for s, active in (
                (tr("Leído", "Read"), card.read),
                (tr("Guardado", "Saved"), card.saved),
                (tr("Actualizado", "Updated"), card.changed),
                (tr("Voto +", "Vote +"), card.vote == 1),
                (tr("Voto −", "Vote −"), card.vote == -1),
            )
            if active
        ]
        meta = " · ".join([src, kind, *flags])
        if cells(meta) > body:
            tail = " · ".join([kind, *flags])
            available = body - cells(tail) - 3
            meta = clip(src, available) + " · " + tail if available >= 6 else tail
        anchored = spacious and context
        if anchored:
            if rows >= 37:
                lines.append("")
            lines.append(_anchor(card, info, idx, total, width, styled))
        room = max(1, rows - len(lines) - 2)
        fields = [
            (
                tr("En breve", "In brief")
                if info.get("news")
                else tr("Hallazgo", "Finding")
                if not info.get("purpose_only")
                else tr("Pregunta", "Question"),
                text,
            ),
            (tr("Límite", "Limit"), caution),
            (tr("Estado", "Status"), " · ".join(flags))
            if anchored and info.get("news") and d.published_at
            else (tr("Fuente", "Source"), meta),
        ]
        expanded = _columns(fields, width, styled) if spacious else []
        if expanded and len(expanded) <= room:
            lines.extend(expanded)
        else:
            limit_lines = (
                textwrap.wrap(tr("Límite · ", "Limit · ") + clean(caution), body)
                if caution and room >= 3
                else []
            )
            budget = max(1, room - 1 - min(len(limit_lines), max(0, room - 2)))
            preview = textwrap.wrap(clean(text), body, max_lines=budget, placeholder="…") or [""]
            lines.extend(indent + _style(clip(t, body), "1", styled) for t in preview)
            remaining = room - 1 - len(preview)
            if limit_lines and remaining:
                for part in textwrap.wrap(
                    tr("Límite · ", "Limit · ") + clean(caution),
                    body,
                    max_lines=remaining,
                    placeholder="…",
                ):
                    lines.append(indent + clip(part, body))
            if room >= 2:
                lines.append(indent + _style(clip(meta, body), "38;5;250", styled))
    else:
        if not label:
            empty = {
                "saved": tr(
                    "Todavía no guardaste noticias. Pulsá g sobre una historia para volver a leerla acá.",
                    "No saved stories yet. Press g on a story to save it here.",
                ),
                "follow": tr(
                    "No hay estudios en seguimiento. Acá aparecen hallazgos que necesitan más evidencia.",
                    "Nothing on the watchlist yet. Studies that need more evidence will appear here.",
                ),
                "week": tr(
                    "No hay historias en el archivo de los últimos siete días.",
                    "No stories in the archive for the last seven days.",
                ),
            }.get(mode, empty)
        indent = " " * gutter if wide else ""
        lines.extend(
            ["", *(indent + line for line in _paragraph(empty, min(width - len(indent), 76)))]
        )
    keys = next(
        (
            k
            for k in (
                tr(
                    "↑↓ elegir    Enter leer    g guardar    +/− votar    / buscar    ? ayuda    q salir",
                    "↑↓ select    Enter read    g save    +/− vote    / search    ? help    q quit",
                ),
                tr(
                    "↑↓ elegir  Enter leer  g guardar  +/− votar  / buscar  ? ayuda  q salir",
                    "↑↓ select  Enter read  g save  +/− vote  / search  ? help  q quit",
                ),
                tr(
                    "↑↓ elegir  Enter leer  / buscar  ? ayuda  q salir",
                    "↑↓ select  Enter read  / search  ? help  q quit",
                ),
                tr("↑↓  Enter leer  / buscar  ?  q salir", "↑↓  Enter read  / search  ?  q quit"),
            )
            if len(k) <= width
        ),
        tr("Enter leer  ? ayuda  q", "Enter read  ? help  q"),
    )
    if not group:
        keys = (
            tr("b quitar filtro  f cambiar  q salir", "b clear filter  f change  q quit")
            if label
            else tr("Tab índice  ? ayuda  q salir", "Tab index  ? help  q quit")
        )
        if not label and width >= 43:
            keys = (
                tr("b volver  ", "b back  ")
                if mode != "today"
                else tr("s fuentes  ", "s sources  ")
            ) + keys
    if label and "/ " in label:
        keys = (
            tr(
                "b quitar búsqueda   / editar   Enter leer   ? ayuda   q salir",
                "b clear search   / edit   Enter read   ? help   q quit",
            )
            if width >= 63
            else tr("b quitar búsqueda  ? ayuda  q salir", "b clear search  ? help  q quit")
        )
    if len(keys) > width:
        keys = (
            tr("b volver  ? ayuda  q", "b back  ? help  q")
            if label or mode != "today"
            else tr("Tab índice  ? ayuda  q", "Tab index  ? help  q")
        )
    footer = fit(message or keys, width)
    if not message and styled:
        footer = re.sub(
            r"(?<!\S)(↑↓|/|Enter|\+/−|e|g|o|q|f|s|b|Tab|\?)(?= |$)",
            lambda m: _style(m[0], "1;33" if m[0] in ("↑↓", "Enter") else "1", True),
            footer,
        )
    frame = (lines + [""] * rows)[: max(0, rows - 1)]
    if spacious and len(lines) <= rows - 2:
        frame[-1] = _style("─" * width, "2", styled)
    return "\n".join(" " * margin + line if line else "" for line in frame + [footer])


_PAGES = {
    "list": "Mis preferencias",
    "sources": "Fuentes",
    "why": "Criterio editorial",
    "menu": "Índice",
    "detail": "Lectura",
    "evidence": "Evidencia",
    "help": "Ayuda · Atajos",
}
_DESCRIPTIONS = (
    "La edición actual y una selección de la semana",
    "Recorré los hallazgos de los últimos siete días",
    "Volvé a las noticias que marcaste con g",
    "Estudios que todavía necesitan más evidencia",
    "Ajustá la lectura y consultá qué temas favorecen tus votos",
)
_HELP = (
    (
        "Recorrer",
        (
            ("Tab", "Índice y preferencias"),
            ("/", "Buscar en la lista. Enter aplica y b quita la búsqueda."),
            ("↑ ↓  j k", "Elegir una noticia o desplazar el texto"),
            ("Enter", "Leer la noticia seleccionada"),
            ("1–9 y 0", "Abrir por número. El 0 abre la décima."),
            ("n / p", "Página siguiente o anterior"),
            ("Esc / b", "Volver"),
            ("q", "Salir"),
        ),
    ),
    (
        "Investigar",
        (
            ("e", "Consultar pasajes y fuentes"),
            ("o", "Abrir el original en el navegador"),
            ("i", "Ver el criterio editorial"),
            ("f", "Filtrar por lectura o afinidad"),
            ("s", "Ver la cobertura y el estado de los canales"),
            ("r", "Consultar fuentes pendientes"),
        ),
    ),
    (
        "Personalizar",
        (
            ("g", "Guardar o quitar de guardados"),
            ("+ / −", "Votar útil o irrelevante"),
            ("d", "Deshacer el último guardado o voto"),
            ("c", "En lectura, marcar como poco clara o deshacer"),
        ),
    ),
)


def page_height(width, rows):
    return max(1, rows - (8 if width >= 88 and rows >= 30 else 4))


def _index(current, width, room, styled):
    body = []
    tall = room >= 20 and width >= 60
    selected = 0
    for i, (name, hint) in enumerate(zip(SECTIONS.values(), _DESCRIPTIONS, strict=True)):
        if i == current:
            selected = len(body)
        line = ("› " if i == current else "  ") + f"{i + 1:02}    {translated(name)}"
        body.append(_style(fit(line, width), "1;33" if i == current else "1", styled))
        if tall:
            body.append(" " * 8 + _style(fit(translated(hint), width - 8), "0", styled))
        if room >= 10:
            body.append("")
    return body, max(0, selected - room + 1)


def _guide(width, styled):
    body = [_style(tr("Símbolos de portada", "Front page symbols"), "1;33", styled)]
    for mark, label in (
        ("›", tr("Seleccionada", "Selected")),
        ("+", tr("Votaste útil", "Voted useful")),
        ("−", tr("Votaste irrelevante", "Voted irrelevant")),
        ("*", tr("Guardada", "Saved")),
        ("·", tr("Leída", "Read")),
        ("—", tr("Tema o prueba sin identificar", "Unknown topic or test")),
    ):
        lines = textwrap.wrap(f"{mark}  {label}", width)
        body.append(_style(mark, "1;33" if mark in "›+−" else "1", styled) + lines[0][1:])
        body.extend(lines[1:])
    body.extend(
        textwrap.wrap(
            tr(
                "El voto reemplaza al asterisco y al punto. El asterisco reemplaza al punto.",
                "Votes take precedence over the star and dot. The star takes precedence over the dot.",
            ),
            width,
        )
    )
    body.append("")
    for name, items in _HELP:
        body.append(_style(translated(name), "1;33", styled))
        for key, description in items:
            key, description = translated(key), translated(description)
            if width < 26:
                body.extend(textwrap.wrap(key + "  " + description, width))
                continue
            for i, line in enumerate(_paragraph(description, width - 14)):
                body.append(_style(f"{key if not i else '':<14}", "1", styled) + line)
        body.append("")
    body.extend(
        textwrap.wrap(
            tr(
                "Los votos quedan en este equipo. NO_COLOR=1 desactiva el color.",
                "Votes stay on this device. NO_COLOR=1 turns off color.",
            ),
            width,
        )
    )
    return body


_HEADINGS = {
    "Tema sugerido · MiniLM",
    "Qué se investigó",
    "Qué encontraron",
    "Por qué importa",
    "Para qué podría servir",
    "Qué falta comprobar",
    "Hasta dónde llega la prueba",
    "Cómo leer la cifra",
    "Extracto original",
    "Estado de los canales",
    "Detalle de la consulta",
    "Cómo leer la cobertura",
    "Fuente y fecha",
    "Qué detectó RADAR",
    "Tus temas",
    "Lectura",
}


def _document(view, lines, width, styled):
    body = []
    headings = {translated(h) for h in _HEADINGS}
    for i, value in enumerate(lines):
        if not value:
            if body and body[-1]:
                body.append("")
            continue
        code = ""
        value = clean(value)
        if view == "sources" and " · " in value and i > 2 and cells(value) < width - 1:
            name, detail_text = value.rsplit(" · ", 1)
            body.append(pair(name, detail_text, width, styled, "", "1"))
            continue
        if view == "list" and re.match(r"^[arc] ", value):
            key, label = value.split(" ", 1)
            label, state = label.rsplit(" ", 1)
            if width >= 36:
                body.append(
                    pair(
                        key + "   " + label,
                        state,
                        width,
                        styled,
                        "1",
                        "1;33" if state in ("sí", "yes") else "0",
                    )
                )
                continue
        if view == "list" and re.match(r"^[+-]\d+\.\d+ ", value):
            score, topic = value.split(" ", 1)
            if cells(value) + 1 < width:
                body.append(
                    pair(
                        topic,
                        (score if english() else score.replace(".", ",")).replace("-", "−"),
                        width,
                        styled,
                        "",
                        "1;33" if score.startswith("+") else "1",
                    )
                )
                continue
        if view == "evidence" and re.match(
            r"^(?:(?:Pasaje|Passage) [0-9]+|Título|Title) · ", value
        ):
            label, _, value = value.partition(" · ")
            body.extend(["", _style(clip(label, width), "1;33", styled)])
        if value in headings or value.startswith(tr("Mis temas · ", "My topics · ")):
            code = "1;33"
        elif i == 1 and view in ("detail", "evidence", "why"):
            code = "1"
        for line in _paragraph(value, width):
            body.append(_style(clip(line, width), code, styled and code))
    return body


def article(view, card, brief, lines, width, rows, styled, offset, message, menu=0, mode="today"):
    """A stable frame with independently scrollable content."""
    room = page_height(width, rows)
    wide = width >= 88 and rows >= 30
    span = min(width, 112)
    measure = min(span, 78)
    if view == "menu":
        body, offset = _index(menu, measure, room, styled)
    elif view == "help":
        body = _guide(measure, styled)
    else:
        if view in ("detail", "evidence"):
            lines = detail(card, brief, view == "evidence")
            lines[0] = lines[0].replace(
                tr("preprint · resultado preliminar", "preprint · preliminary result"),
                tr("Estudio preliminar", "Preliminary study"),
            )
            if view == "evidence" and brief and brief.get("evidence"):
                lines = [line for line in lines if not line.startswith("Original · ")]
        if view == "why":
            lines = ["", *lines[1:]]
        body = _document(view, lines, measure, styled)
    last = max(0, len(body) - room)
    offset = min(offset, last)
    title = translated(_PAGES[view])
    progress = f"{offset + 1}–{min(offset + room, len(body))} / {len(body)}" if last else ""
    if view == "menu":
        progress = f"{menu + 1:02} / {len(SECTIONS):02}"
    path = (
        f"   /   {translated(SECTIONS[mode])}   /   "
        if view in ("detail", "evidence", "why")
        else "   /   "
    )
    brand = "RADAR" + path if span >= 64 else ""
    top = pair(brand + title, progress, span, styled, "", "1;33")
    if brand:
        top = top.replace(
            brand + title,
            _style("RADAR", "1;33", styled)
            + _style(path, "0", styled)
            + _style(title, "1", styled),
            1,
        )
    rule = _style("─" * span, "2", styled)
    header = [top, _style("━" * 5, "33", styled) + _style("─" * (span - 5), "2", styled)]
    if wide:
        header = ["", *header, "", ""]
    actions = {
        "menu": tr(
            "↑↓ elegir   Enter abrir   1–5 sección   Tab volver   q salir",
            "↑↓ select   Enter open   1–5 section   Tab back   q quit",
        ),
        "list": tr(
            "a avisos   r actualización   c contexto   b volver   ? ayuda   q salir",
            "a alerts   r refresh   c context   b back   ? help   q quit",
        ),
        "detail": tr(
            "b volver   e evidencia   i criterio   c claridad   g guardar   +/− votar   o original   q salir",
            "b back   e evidence   i criteria   c clarity   g save   +/− vote   o original   q quit",
        ),
        "evidence": tr(
            "b volver   o original   ? ayuda   q salir", "b back   o original   ? help   q quit"
        ),
        "sources": tr(
            "b volver   r actualizar   ? ayuda   q salir", "b back   r refresh   ? help   q quit"
        ),
        "why": tr(
            "b volver   e evidencia   ? ayuda   q salir", "b back   e evidence   ? help   q quit"
        ),
        "help": tr("b volver   Tab índice   q salir", "b back   Tab index   q quit"),
    }
    hints = actions[view]
    if last and view != "menu":
        hints = tr("n/p página   ", "n/p page   ") + hints
    if len(hints) > span and view == "detail" and span >= 64:
        hints = (tr("n/p página   ", "n/p page   ") if last else "") + tr(
            "b volver   e evidencia   i criterio   ? ayuda   q salir",
            "b back   e evidence   i criteria   ? help   q quit",
        )
    if len(hints) > span and view == "list" and span >= 38:
        hints = ("n/p  " if last else "") + tr(
            "a avisos  r auto  c contexto  b volver", "a alerts  r auto  c context  b back"
        )
    if len(hints) > span:
        hints = (
            tr("↑↓ elegir  Enter abrir  b volver", "↑↓ select  Enter open  b back")
            if view == "menu"
            else (tr("n/p página  ", "n/p page  ") if last else "")
            + tr("b volver  ? ayuda  q salir", "b back  ? help  q quit")
        )
    footer = fit(message or hints, span)
    if styled and not message:
        footer = re.sub(
            r"(?<!\S)(\S+)(?= )",
            lambda m: (
                _style(m[0], "1;33", True)
                if m.start() == 0 or hints[m.start() - 2 : m.start()] == "  "
                else m[0]
            ),
            footer,
        )
    margin = " " * ((width - span) // 2)
    indent = " " * ((width - measure) // 2)
    visible = body[offset : offset + room]
    frame = [margin + line if line else "" for line in header] + [
        indent + line if line else "" for line in visible
    ]
    frame += [""] * max(0, rows - len(frame) - 2)
    return "\n".join((frame + [margin + rule, margin + footer])[:rows]), offset
