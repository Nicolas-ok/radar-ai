"""Value types shared by ingestion, review and reading. No I/O on import."""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import NamedTuple
from urllib.parse import unquote, urlsplit, urlunsplit

RULE_VERSION = "4.10.0"
DAILY_LIMIT = 10


@dataclass(frozen=True)
class Item:
    id: str
    source: str
    kind: str
    published_at: datetime | None
    url: str
    work_id: str | None
    title: str
    text: str
    version: str = ""
    feed: str = ""


class EvidenceWindow(NamedTuple):
    """Offsets in the immutable primary text, including the evaluation context."""

    start: int
    end: int
    context_start: int
    context_end: int
    score: int


@dataclass(frozen=True)
class Decision:
    primary: Item
    members: tuple[Item, ...]
    status: str
    reasons: tuple[str, ...]
    signals: tuple[str, ...]
    passage: str
    score: int
    published_at: datetime | None
    windows: tuple[EvidenceWindow, ...] = ()


def utc(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("Se requiere zona horaria")
    return value.astimezone(UTC)


def parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Se esperaba una fecha ISO 8601 con zona")
    try:
        return utc(datetime.fromisoformat(value))
    except (ValueError, OverflowError) as exc:
        raise ValueError("Fecha ISO 8601 inválida o sin zona horaria") from exc


_ESC = re.compile(
    r"(?:\x1b\]|\x9d).*?(?:\x07|\x1b\\|\x9c|$)|"
    r"(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]|\x1b[@-_]",
    re.S,
)
_TAGS = re.compile(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1\s*>|</?[a-zA-Z][^<>]*>", re.I | re.S)


def clean(value: str) -> str:
    """Strip markup and terminal controls. Output is rendered as plain text only."""
    value = _ESC.sub("", html.unescape(value))
    value = _TAGS.sub(" ", value)
    value = "".join(" " if unicodedata.category(c) in {"Cc", "Cf", "Cs"} else c for c in value)
    return " ".join(value.split())


def fold(value: str) -> str:
    if value.isascii():
        return value.lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", value.casefold()) if not unicodedata.combining(c)
    )


def canonical_url(value: str) -> str:
    """Keep semantic query components byte-for-byte, including repeated keys."""
    try:
        parts = urlsplit(value.strip())
        host = (parts.hostname or "").casefold().rstrip(".")
        if parts.scheme not in ("http", "https") or not host or parts.username is not None:
            return ""
        port = parts.port
        if ":" in host:
            host = f"[{host}]"
        if port and (parts.scheme, port) not in {("https", 443), ("http", 80)}:
            host += f":{port}"
        params = [
            p
            for p in parts.query.split("&")
            if not re.match(r"^(?:utm_[^=]+|fbclid|gclid|mc_cid|mc_eid)=", p, re.I)
        ]
        return urlunsplit((parts.scheme, host, parts.path or "/", "&".join(params), ""))
    except ValueError:
        return ""


_ARXIV = re.compile(
    r"(?:(?:https?://)?(?:www\.|export\.)?arxiv\.org/(?:abs|pdf|html)/|arxiv:\s*)?"
    r"((?:\d{4}\.\d{4,5}|[a-z.-]+/\d{7}))(?:v\d+)?(?:\.pdf)?",
    re.I,
)
_DOI = re.compile(r"(?:(?:https?://)?(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/\S+)", re.I)


def normalize_work(value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    value = value.strip()
    key = unquote(value.split("#")[0].split("?")[0]) if "://" in value else value
    if match := _ARXIV.fullmatch(key.rstrip("/")):
        return "arxiv:" + match[1].lower()
    if match := _DOI.fullmatch(key):
        return "doi:" + match[1].lower()
    return canonical_url(value) if "://" in value else value
