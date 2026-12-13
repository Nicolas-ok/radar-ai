"""Monochrome interactive edition. Return complete frames, without terminal I/O."""

import re
import textwrap
import unicodedata

from .core import clean
from .preferences import topics
from .reader import _focus, _label, _style, _title, clip, detail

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
    lines = ["Lectura", ""]
    for key, label, value in (
        ("a", "Avisos de hallazgos afines", options.alerts),
        ("r", "Actualizar mientras leo", options.auto),
        ("c", "Contexto en portada", options.context),
    ):
        lines.append(f"{key}   {label:<29} {'sí' if value else 'no'}")
    lines += ["", f"Mis temas · {votes} votos locales"]
    if not db.personalize:
        lines.append("Personalización desactivada en config.toml")
    elif not prefs.voted:
        lines.append("Votá con + o − para orientar las próximas ediciones.")
    else:
        lines.append("")
        for label, value in prefs.scores():
            lines.append(f"{value:+.2f}   {label}")
        lines += ["", "Un valor positivo da más prioridad al tema. Uno negativo la reduce."]
    lines += [
        "",
        "Tus votos quedan en esta Mac. Los cambios se aplican a los próximos lugares libres.",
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


def study_line(card, brief):
    d = card.decision
    if d.status == "withdrawn":
        return _title(card, None), "Retirado"
    info = brief or {}
    title = clean(info.get("short") or _title(card, brief))
    fact = clean(info.get("fact", ""))
    if card.changed:
        fact = "Actualizado"
    elif not fact:
        fact = next(iter(topics(d.primary)), _label(card).split(" · ")[0])
    return title, fact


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
    title = clip(clean(_title(card, info)), width - len(position) - 6)
    return pair(title, position, width, styled, "1", "1;33")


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
                _style(f"{caption:<16}", "1;33" if label == "Hallazgo" else "0", styled)
                + "    "
                + _style(line, "1" if label == "Hallazgo" else "0", styled)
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
    status = clean(header).replace("fuentes", "canales")
    if date and wide:
        status = status.replace(" ".join(date.split()[1:3]) + " · ", "")
    status = re.sub(r"(\d\d:\d\d) (?!·)", r"\1 · ", status)
    if not wide:
        status = status.replace("Cobertura parcial", "Parcial").replace(" canales", "")
    brand = "radar" + ("    " + date if date and wide else "")
    if len(brand) + len(status) + 1 > width:
        brand = "radar"
    lines = [
        pair(brand, status, width, styled, "1")
        if len(brand) + len(status) < width
        else clip(status, width)
    ]
    if spacious:
        name = "RADAR   /   Pliego"
        if cells(name) + cells(date) + cells(status) + 8 <= width:
            left = name + ("     " + date if date else "")
            lines[0] = pair(left, status, width, styled, "", "0").replace(
                name,
                _style("RADAR", "1;33", styled)
                + _style("   /   ", "2", styled)
                + _style("Pliego", "1", styled),
                1,
            )
        lines.insert(0, "")
        lines.append(_style("━" * 5, "33", styled) + _style("─" * (width - 5), "2", styled))
    if roomy:
        lines.append("")
    section = SECTIONS[mode]
    if mode == "today" and recap and len(recap) == total:
        section = "De la semana · sin novedades hoy"
    if label:
        section += " · " + label
    if total > len(group):
        section += f"   {start + 1}–{start + len(group)}/{total}  n/p"
    if group and all(c.read for c in group):
        section += " · " + ("Edición leída" if total == len(group) else "Página leída")
    if mode == "follow":
        section += " · en revisión"
    boundary = next((n for n, c in enumerate(group) if c.key in recap), None)
    split = boundary is not None and len(recap) != total

    def heading(name, first=True):
        lines.append(
            pair(
                " " * gutter + name,
                "En el estudio" if first and wide and group else "",
                width,
                styled,
                "1",
                "2",
            )
        )

    if boundary != 0 or not split:
        heading(section)
    for n, (card, brief) in enumerate(zip(group, briefs, strict=True)):
        if n == boundary and split:
            if spacious and n:
                lines.append("")
            heading("De la semana", first=n == 0)
        title, fact = study_line(card, brief)
        active = n == focus
        prefix = ("›" if active else " ") + f"{n + 1:02}"
        mark = {1: "+", -1: "−", 0: ""}[card.vote] or (
            "*" if card.saved else "·" if card.read else ""
        )
        if wide and fact and title.startswith(fact + " · "):
            title = title[len(fact) + 3 :]
            title = title[:1].upper() + title[1:]
        if not wide or cells(fact) > width // 3:
            fact = ""
        space = max(1, width - gutter - 1 - cells(fact))
        left = clip(title, space)
        code = "1;33" if active else "2" if card.read else ""
        lines.append(
            _style(prefix, "1;33" if active else "2", styled)
            + ("  " if spacious else "")
            + _style(mark or " ", "1;33" if card.vote else "1", styled)
            + ("  " if spacious else " ")
            + pair(left, fact, width - gutter, styled, code, "1" if active else "2")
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
        text = info.get("summary") or "Extracto original · " + _focus(d.passage)
        extra = info.get("use") or info.get("context") if context else ""
        caution = info.get("limit", "") if d.status != "withdrawn" else ""
        if d.status == "withdrawn":
            text, extra = (
                "La fuente retiró este resultado. Abrí la ficha para consultar el aviso.",
                "",
            )
        src = clean(d.primary.source).split(",")[0]
        kind = _label(card).split(" · ")[0]
        if kind == "preprint":
            kind = "estudio preliminar"
        flags = [
            s
            for s, active in (
                ("Leído", card.read),
                ("Guardado", card.saved),
                ("Actualizado", card.changed),
                ("Voto +", card.vote == 1),
                ("Voto −", card.vote == -1),
            )
            if active
        ]
        meta = " · ".join([src, kind, *flags])
        if cells(meta) > body:
            tail = " · ".join([kind, *flags])
            available = body - cells(tail) - 3
            meta = clip(src, available) + " · " + tail if available >= 6 else tail
        if spacious and rows >= 37:
            lines.extend(["", _anchor(card, info, idx, total, width, styled)])
        elif spacious:
            lines[-1] = _anchor(card, info, idx, total, width, styled)
        room = max(1, rows - len(lines) - 3)
        fields = [("Hallazgo", text)]
        if context and d.status != "withdrawn":
            fields.extend(
                [("Por qué importa", info.get("context")), ("Posible uso", info.get("use"))]
            )
        fields.extend([("Límite", caution), ("Fuente", meta)])
        expanded = _columns(fields, width, styled) if spacious else []
        if expanded and len(expanded) <= room:
            lines.extend(expanded)
        else:
            preview = textwrap.wrap(clean(text), body, max_lines=room, placeholder="…") or [""]
            note = textwrap.wrap(clean(extra), body) if extra else []
            limits = textwrap.wrap(clean(caution), body)
            if len(note) + len(limits) + len(preview) <= room:
                note.extend(limits)
            elif len(limits) + len(preview) <= room and limits:
                note = limits
            elif len(note) + len(preview) > room:
                note = []
            why = clean(info.get("context", "")) if context and d.status != "withdrawn" else ""
            if why and why not in (text, extra, caution) and extra and caution:
                explanation = textwrap.wrap(why, body)
                if len(preview) + len(explanation) + len(note) + 2 <= room and note and limits:
                    note = explanation + note
            spare = room - len(preview) - len(note)
            if spare >= 3:
                lines.append("")
                spare -= 1
            lines.extend(indent + _style(clip(t, body), "1", styled) for t in preview)
            if note and spare:
                lines.append("")
                spare -= 1
            lines.extend(indent + clip(t, body) for t in note)
            if spare:
                lines.append("")
            lines.append(indent + _style(clip(meta, body), "2", styled))
    else:
        if not label:
            empty = {
                "saved": "Todavía no guardaste noticias. Pulsá g sobre una historia para volver a leerla acá.",
                "follow": "No hay estudios en seguimiento. Acá aparecen hallazgos que necesitan más evidencia.",
                "week": "No hay historias en el archivo de los últimos siete días.",
            }.get(mode, empty)
        indent = " " * gutter if wide else ""
        lines.extend(
            ["", *(indent + line for line in _paragraph(empty, min(width - len(indent), 76)))]
        )
    keys = next(
        (
            hint
            for hint in (
                "↑↓ elegir  Enter leer  g guardar  +/− votar  Tab índice  s fuentes  ? ayuda  q salir",
                "↑↓ elegir  Enter leer  g guardar  +/− votar  Tab índice  ? ayuda  q salir",
                "↑↓ elegir  Enter leer  g guardar  Tab índice  ? ayuda  q salir",
                "↑↓  Enter leer  Tab índice  ? ayuda  q",
            )
            if len(hint) <= width
        ),
        "Enter leer  ? ayuda  q",
    )
    if spacious:
        actions = "↑↓ elegir   Enter leer   e evidencia   g guardar   +/− votar   o original"
        utility = "Tab índice   s fuentes   ? ayuda   q salir"
        if len(actions) + len(utility) + 3 > width:
            actions = actions.replace("   ", "  ")
        if len(actions) + len(utility) + 2 > width:
            utility = "Tab índice   ? ayuda   q salir"
        if len(actions) + len(utility) + 2 > width:
            utility = "? ayuda   q salir"
        keys = actions + " " * (width - len(actions) - len(utility)) + utility
    if not group:
        keys = "b quitar filtro  f cambiar  q salir" if label else "Tab índice  ? ayuda  q salir"
        if not label and width >= 43:
            keys = ("b volver  " if mode != "today" else "s fuentes  ") + keys
    if len(keys) > width:
        keys = "b volver  ? ayuda  q" if label or mode != "today" else "Tab índice  ? ayuda  q"
    footer = fit(message or keys, width)
    if not message and styled:
        footer = re.sub(
            r"(?<!\S)(↑↓|Enter|\+/−|e|g|o|q|f|s|b|Tab|\?)(?= |$)",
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
        line = ("› " if i == current else "  ") + f"{i + 1:02}    {name}"
        body.append(_style(fit(line, width), "1;33" if i == current else "1", styled))
        if tall:
            body.append(" " * 8 + _style(fit(hint, width - 8), "0", styled))
        if room >= 10:
            body.append("")
    return body, max(0, selected - room + 1)


def _guide(width, styled):
    body = [_style("Símbolos de portada", "1;33", styled), ""]
    for mark, label in (
        ("›", "Seleccionada"),
        ("+", "Votaste útil"),
        ("−", "Votaste irrelevante"),
        ("*", "Guardada"),
        ("·", "Leída"),
    ):
        lines = textwrap.wrap(f"{mark}  {label}", width)
        body.append(_style(mark, "1;33" if mark in "›+−" else "1", styled) + lines[0][1:])
        body.extend(lines[1:])
    body.extend(
        textwrap.wrap(
            "El voto reemplaza al asterisco y al punto. El asterisco reemplaza al punto.",
            width,
        )
    )
    body.append("")
    for name, items in _HELP:
        body.append(_style(name, "1;33", styled))
        for key, description in items:
            if width < 26:
                body.extend(textwrap.wrap(key + "  " + description, width))
                continue
            for i, line in enumerate(_paragraph(description, width - 14)):
                body.append(_style(f"{key if not i else '':<14}", "1", styled) + line)
        body.append("")
    body.extend(
        textwrap.wrap("Los votos quedan en esta Mac. NO_COLOR=1 desactiva el color.", width)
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
                        "1;33" if state == "sí" else "0",
                    )
                )
                continue
        if view == "list" and re.match(r"^[+-]\d+\.\d+ ", value):
            score, topic = value.split(" ", 1)
            if cells(value) + 1 < width:
                body.append(
                    pair(
                        topic,
                        score.replace(".", ",").replace("-", "−"),
                        width,
                        styled,
                        "",
                        "1;33" if score.startswith("+") else "1",
                    )
                )
                continue
        if view == "evidence" and re.match(r"^(?:Pasaje [0-9]+|Título) · ", value):
            label, _, value = value.partition(" · ")
            body.extend(["", _style(clip(label, width), "1;33", styled)])
        if value in _HEADINGS or value.startswith("Mis temas · "):
            code = "1;33"
        elif i == 1 and view in ("detail", "evidence", "why"):
            code = "1"
        for line in _paragraph(value, width):
            body.append(_style(clip(line, width), code, styled and code))
    return body


def article(view, card, brief, lines, width, rows, styled, offset, message, menu=0):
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
            lines[0] = lines[0].replace("preprint · resultado preliminar", "Estudio preliminar")
            if view == "evidence" and brief and brief.get("evidence"):
                lines = [line for line in lines if not line.startswith("Original · ")]
        if view == "why":
            lines = ["", *lines[1:]]
        body = _document(view, lines, measure, styled)
    last = max(0, len(body) - room)
    offset = min(offset, last)
    title = _PAGES[view]
    progress = f"{offset + 1}–{min(offset + room, len(body))} / {len(body)}" if last else ""
    if view == "menu":
        progress = f"{menu + 1:02} / {len(SECTIONS):02}"
    brand = "RADAR   /   Pliego   /   " if span >= 64 else ""
    top = pair(brand + title, progress, span, styled, "", "1;33")
    if brand:
        top = top.replace(
            brand + title,
            _style("RADAR", "1;33", styled)
            + _style("   /   Pliego   /   ", "2", styled)
            + _style(title, "1", styled),
            1,
        )
    rule = _style("─" * span, "2", styled)
    header = [top, _style("━" * 5, "33", styled) + _style("─" * (span - 5), "2", styled)]
    if wide:
        header = ["", *header, "", ""]
    actions = {
        "menu": "↑↓ elegir   Enter abrir   1–5 sección   Tab volver   q salir",
        "list": "a avisos   r actualización   c contexto   b volver   ? ayuda   q salir",
        "detail": "b volver   e evidencia   i criterio   c claridad   g guardar   +/− votar   o original   q salir",
        "evidence": "b volver   o original   ? ayuda   q salir",
        "sources": "b volver   r actualizar   ? ayuda   q salir",
        "why": "b volver   e evidencia   ? ayuda   q salir",
        "help": "b volver   Tab índice   q salir",
    }
    hints = actions[view]
    if last and view != "menu":
        hints = "n/p página   " + hints
    if len(hints) > span and view == "detail" and span >= 64:
        hints = (
            "n/p página   " if last else ""
        ) + "b volver   e evidencia   i criterio   ? ayuda   q salir"
    if len(hints) > span and view == "list" and span >= 38:
        hints = ("n/p  " if last else "") + "a avisos  r auto  c contexto  b volver"
    if len(hints) > span:
        hints = (
            "↑↓ elegir  Enter abrir  b volver"
            if view == "menu"
            else ("n/p página  " if last else "") + "b volver  ? ayuda  q salir"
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
