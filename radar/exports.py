"""Portable, read-only views of the linear selection. No fetching or profile identifiers."""

import json
import re
from urllib.parse import quote

from .conditions import conditions, revision_note
from .core import clean
from .i18n import english, tr
from .reader import _title, original_url, reading_text


def _story(card, brief, recap, include_text):
    decision = card.decision
    item = decision.primary
    title = clean(item.title)
    text = clean(item.text)
    has_body = bool(text and text != title)
    withdrawn = decision.status == "withdrawn"
    if withdrawn:
        summary = tr("La fuente retiró el resultado.", "The source withdrew the result.")
    else:
        summary = reading_text(brief) if brief else decision.passage
    condition = None if withdrawn else conditions(item)
    record = {
        "title": clean(_title(card, brief)),
        "original_title": title,
        "source": clean(item.source),
        "url": original_url(card) or None,
        "published_at": item.published_at.isoformat() if item.published_at else None,
        "status": decision.status,
        "revision": revision_note(card) or None,
        "conditions": {"label": condition[0], "quote": condition[1]} if condition else None,
        "from_week": card.key in recap,
        "summary": clean(summary),
        "context": clean(brief.get("context") or "") if brief and not withdrawn else "",
        "limitation": clean(brief.get("limit") or "") if brief and not withdrawn else "",
        "evidence": "feed_text" if has_body else "title_only",
    }
    if brief and brief.get("translated") and not withdrawn:
        record["translation"] = "Qwen"
    if include_text:
        record["source_text"] = text if has_body else None
    return record


def story_text(card, brief, demo=False):
    """One self-contained plain-text story, without personal reading state."""
    row = _story(card, brief, (), False)
    lines = [row["title"] or row["original_title"]]
    if demo:
        lines.insert(0, tr("DEMO ficticia", "Fictional demo"))
    if row["summary"] and row["summary"] not in lines:
        excerpt = row["status"] != "withdrawn" and (
            not brief or brief.get("news") or brief.get("quote_only")
        )
        prefix = tr("Extracto original · ", "Original excerpt · ") if excerpt else ""
        if brief and brief.get("translated"):
            prefix = "Resumen local de Qwen · "
        lines.extend(["", prefix + row["summary"]])
    condition = row["conditions"]
    for label, value in (
        (tr("Qué cambió", "What changed"), row["revision"]),
        (tr("Condiciones", "Conditions"), condition and condition["quote"]),
        (tr("Por qué importa", "Why it matters"), row["context"]),
        (tr("Límite", "Limitation"), row["limitation"]),
    ):
        if value and not any(value in line for line in lines):
            lines.append(label + " · " + value)
    source = row["source"]
    if row["published_at"]:
        source += " · " + row["published_at"][:10]
    lines.extend(["", tr("Fuente · ", "Source · ") + source])
    if row["url"]:
        lines.append(row["url"])
    return "\n".join(lines)


def _escape(text):
    # Source material must not introduce Markdown links, images or HTML.
    return re.sub(r"([\\`*_{}\[\]<>|#!~])", r"\\\1", text.replace("&", "&amp;"))


def render(cards, summaries, mode, demo, recap, output, include_text):
    records = [
        _story(card, brief, recap, include_text)
        for card, brief in zip(cards, summaries, strict=True)
    ]
    if output == "json":
        return json.dumps(
            {
                "schema_version": 1,
                "language": "en" if english() else "es",
                "view": "demo" if demo else mode,
                "demo": demo,
                "stories": records,
            },
            ensure_ascii=False,
            indent=2,
        )

    lines = ["# RADAR" + (tr(" · DEMO ficticia", " · Fictional demo") if demo else "")]
    if not records:
        lines += ["", tr("Sin notas disponibles.", "No stories available.")]
    for index, row in enumerate(records, 1):
        lines += ["", f"## {index}. {_escape(row['title'])}", ""]
        source = _escape(row["source"])
        if row["url"]:
            url = quote(row["url"], safe=":/?=&#%+;,@!$'-._~")
            source = f"[{source}](<{url}>)"
        if row["published_at"]:
            source += " · " + row["published_at"][:10]
        if row["from_week"]:
            source += tr(" · De la semana", " · This week")
        prefix = "Qwen · " if row.get("translation") else ""
        lines += [source, "", prefix + _escape(row["summary"])]
        if row["revision"]:
            lines += [
                "",
                "**" + tr("Qué cambió", "What changed") + "** · " + _escape(row["revision"]),
            ]
        if condition := row["conditions"]:
            if condition["quote"] != row["summary"]:
                lines += ["", "**" + condition["label"] + "** · " + _escape(condition["quote"])]
        if row["context"] and row["context"] != row["summary"]:
            lines += [
                "",
                "**" + tr("Por qué importa", "Why it matters") + "** · " + _escape(row["context"]),
            ]
        if row["limitation"]:
            lines += ["", "**" + tr("Límite", "Limitation") + "** · " + _escape(row["limitation"])]
        if include_text:
            if row["source_text"] and row["source_text"] == row["summary"]:
                lines += [
                    "",
                    tr(
                        "El resumen reproduce todo el texto local, que puede ser un extracto.",
                        "The summary matches the local text, which may be an excerpt.",
                    ),
                ]
            elif row["source_text"]:
                lines += [
                    "",
                    tr(
                        "**Texto local · puede ser un extracto**",
                        "**Local text · may be an excerpt**",
                    ),
                    "",
                    "> " + _escape(row["source_text"]),
                ]
            else:
                lines += ["", tr("Solo título.", "Title only.")]
    return "\n".join(lines)
