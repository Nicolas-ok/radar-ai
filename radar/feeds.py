"""Lectura pública acotada. Sólo una copia íntegra del canal reemplaza la anterior."""

from __future__ import annotations

import gzip
import hashlib
import http.client
import io
import ipaddress
import json
import re
import socket
import ssl
import time
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from . import __version__
from .core import Item, canonical_url, clean, fold, normalize_work, parse_time, utc


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    hours: int
    kind: str
    articles: re.Pattern[str]
    language: str = ""
    relay: bool = False


SOURCES = {
    "arxiv": Source(
        "arXiv",
        "https://rss.arxiv.org/rss/cs.AI+cs.LG+cs.RO",
        12,
        "preprint",
        re.compile(r"https://arxiv\.org/abs/[\w./-]+"),
    ),
    "arxiv_apps": Source(
        "arXiv · aplicaciones",
        "https://rss.arxiv.org/rss/cs.CV+cs.CL+cs.SY+cs.HC+physics.app-ph+cond-mat.mtrl-sci+q-bio.QM",
        12,
        "preprint",
        re.compile(r"https://arxiv\.org/abs/[\w./-]+"),
    ),
    "mit": Source(
        "MIT News",
        "https://news.mit.edu/topic/mitartificial-intelligence2-rss.xml",
        3,
        "news",
        re.compile(r"https://news\.mit\.edu/\d{4}/[\w-]+/?"),
    ),
    "openai": Source(
        "OpenAI",
        "https://openai.com/news/rss.xml",
        3,
        "lab",
        re.compile(r"https://openai\.com/(?:index|research|blog)/[\w/-]+"),
    ),
    "deepmind": Source(
        "Google DeepMind",
        "https://deepmind.google/blog/rss.xml",
        3,
        "lab",
        re.compile(r"https://deepmind\.google/(?:discover/)?blog/[\w-]+/?"),
    ),
}


PILOT = {
    **{
        key: Source(
            "OpenAlex · " + label,
            "https://api.openalex.org/works",
            12,
            "journal",
            re.compile(r"https://(?:doi\.org|openalex\.org)/.+"),
        )
        for key, label in (
            ("materials", "materiales"),
            ("robotics", "robótica"),
            ("efficiency", "eficiencia"),
        )
    },
    "pubmed": Source(
        "PubMed",
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/",
        12,
        "journal",
        re.compile(r"https://pubmed\.ncbi\.nlm\.nih\.gov/\d+/"),
    ),
    "ieee_ai": Source(
        "IEEE Spectrum · IA",
        "https://spectrum.ieee.org/feeds/topic/artificial-intelligence.rss",
        6,
        "news",
        re.compile(r"https://spectrum\.ieee\.org/[\w/-]+"),
    ),
    "ieee_robot": Source(
        "IEEE Spectrum · robótica",
        "https://spectrum.ieee.org/feeds/topic/robotics.rss",
        6,
        "news",
        re.compile(r"https://spectrum\.ieee\.org/[\w/-]+"),
    ),
    "bair": Source(
        "Berkeley AI Research",
        "https://bair.berkeley.edu/blog/feed.xml",
        12,
        "lab",
        re.compile(r"https://bair\.berkeley\.edu/blog/[\w/-]+"),
    ),
    "msr": Source(
        "Microsoft Research",
        "https://www.microsoft.com/en-us/research/feed/",
        12,
        "lab",
        re.compile(r"https://www\.microsoft\.com/en-us/research/blog/[\w/-]+"),
    ),
}
SOURCES.update(PILOT)

_XATAKA = re.compile(r"https://www\.xataka\.com/[\w-]+/[\w-]+/?")
AUTHORS = {
    "jeff_su": Source(
        "Jeff Su", "https://www.jeffsu.org/rss/", 12, "news",
        re.compile(r"https://www\.jeffsu\.org/[\w-]+/?"), "en",
    ),
    "product_talk": Source(
        "Product Talk", "https://www.producttalk.org/rss/", 12, "news",
        re.compile(r"https://www\.producttalk\.org/[\w-]+/?"), "en",
    ),
    "why_try_ai": Source(
        "Why Try AI", "https://www.whytryai.com/feed", 12, "news",
        re.compile(r"https://www\.whytryai\.com/p/[\w-]+/?"), "en",
    ),
    "aakash": Source(
        "Aakash Gupta", "https://www.news.aakashg.com/feed", 12, "news",
        re.compile(r"https://www\.news\.aakashg\.com/p/[\w-]+/?"), "en",
    ),
    "addy": Source(
        "Addy Osmani", "https://addyo.substack.com/feed", 12, "news",
        re.compile(r"https://addyo\.substack\.com/p/[\w-]+/?"), "en",
    ),
    "product_compass": Source(
        "Product Compass", "https://www.productcompass.pm/feed", 12, "news",
        re.compile(r"https://www\.productcompass\.pm/p/[\w-]+/?"), "en",
    ),
    "torres": Source(
        "Daniel Torres Burriel", "https://dani.torresburriel.com/feed/", 12, "news",
        re.compile(r"https://dani\.torresburriel\.com/[\w-]+/?"), "es",
    ),
    "how_i_ai": Source(
        "How I AI", "https://anchor.fm/s/1035b1568/podcast/rss", 6, "news",
        re.compile(r"https://podcasters\.spotify\.com/pod/show/pen-name/episodes/[\w%-]+/?"), "en",
    ),
    "peter_yang": Source(
        "Peter Yang", "https://creatoreconomy.so/feed", 6, "news",
        re.compile(r"https://creatoreconomy\.so/p/[\w-]+/?"), "en",
    ),
    "mollick": Source(
        "Ethan Mollick", "https://www.oneusefulthing.org/feed", 6, "news",
        re.compile(r"https://www\.oneusefulthing\.org/p/[\w-]+/?"), "en",
    ),
    "ai_hero": Source(
        "Matt Pocock", "https://www.aihero.dev/rss.xml", 12, "news",
        re.compile(r"https://www\.aihero\.dev/[\w/-]+"), "en",
    ),
    "harper": Source(
        "Harper Reed", "https://harper.blog/index.xml", 12, "news",
        re.compile(r"https://harper\.blog/\d{4}/\d{2}/\d{2}/[\w-]+/?"), "en",
    ),
}
DIGEST = {
    **AUTHORS,
    "xataka_robots": Source(
        "Xataka", "https://www.xataka.com/tag/robots/rss2.xml", 6, "news", _XATAKA, "es"
    ),
    "xataka_ai": Source(
        "Xataka",
        "https://www.xataka.com/categoria/robotica-e-ia/rss2.xml",
        4,
        "news",
        _XATAKA,
        "es",
    ),
    "robot_report": Source(
        "The Robot Report",
        "https://www.therobotreport.com/feed/",
        6,
        "news",
        re.compile(r"https://www\.therobotreport\.com/[\w-]+/?"),
        "en",
        relay=True,
    ),
    "willison": Source(
        "Simon Willison",
        "https://simonwillison.net/atom/everything/",
        6,
        "news",
        re.compile(r"https://simonwillison\.net/\d{4}/\w+/\d+/[\w-]+/?"),
        "en",
    ),
}
_HN_URL = re.compile(r"https://news\.ycombinator\.com/item\?id=[0-9]{1,15}")
COMMUNITY = {"hacker_news": "story", "show_hn": "show_hn"}
DIGEST.update(
    {
        "hacker_news": Source(
            "Hacker News", "https://hn.algolia.com/api/v1/search", 2, "news", _HN_URL, "en"
        ),
        "show_hn": Source(
            "Show HN", "https://hn.algolia.com/api/v1/search", 2, "news", _HN_URL, "en"
        ),
        "github_log": Source(
            "GitHub Changelog",
            "https://blog.github.com/changelog/feed/",
            3,
            "news",
            re.compile(r"https://(?:blog\.github\.com|github\.blog)/changelog/[\w-]+/?"),
            "en",
        ),
        "hugging_face": Source(
            "Hugging Face",
            "https://huggingface.co/blog/feed.xml",
            4,
            "news",
            re.compile(r"https://huggingface\.co/blog/[\w./-]+"),
            "en",
        ),
        "nvidia_dev": Source(
            "NVIDIA Developer",
            "https://developer.nvidia.com/blog/feed/",
            4,
            "news",
            re.compile(r"https://developer\.nvidia\.com/blog/[\w-]+/?"),
            "en",
        ),
        "tech_ai": Source(
            "TechCrunch",
            "https://techcrunch.com/category/artificial-intelligence/feed/",
            3,
            "news",
            re.compile(r"https://techcrunch\.com/\d{4}/\d{2}/\d{2}/[\w-]+/?"),
            "en",
        ),
    }
)
SOURCES.update(DIGEST)


@dataclass
class Batch:
    items: list[Item] = field(default_factory=list)
    etag: str = ""
    modified: str = ""
    total: int = 0
    unchanged: bool = False
    warnings: list[str] = field(default_factory=list)
    interest: dict[str, int] = field(default_factory=dict)


class FeedError(Exception):
    def __init__(self, message: str, retry_after: int = 0):
        super().__init__(message)
        self.retry_after = retry_after


def _date(value: str) -> datetime | None:
    if value:
        try:
            return parse_time(value)
        except ValueError:
            try:
                return utc(parsedate_to_datetime(value))
            except (TypeError, ValueError, OverflowError):
                pass
    return None


def _decode(data: bytes, encoding: str, limit: int) -> bytes:
    if encoding == "gzip":
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            data = stream.read(limit + 1)
    elif encoding not in ("", "identity"):
        raise FeedError("Codificación HTTP no admitida")
    if len(data) > limit:
        raise FeedError("Respuesta demasiado grande")
    return data


class _PublicHTTPS(http.client.HTTPSConnection):
    """Resolver una vez y conectar al IP verificado, conservando SNI y validación TLS."""

    def connect(self):
        addresses = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        addresses = [ipaddress.ip_address(row[4][0]) for row in addresses]
        if not addresses or any(not ip.is_global or ip.is_multicast for ip in addresses):
            raise FeedError("Destino de red no autorizado")
        # Prefer one address of each family while keeping the two-attempt budget.
        alternate = next((ip for ip in addresses if ip.version != addresses[0].version), None)
        if alternate is not None:
            addresses = [addresses[0], alternate]
        for i, ip in enumerate(addresses[:2]):
            try:
                raw = socket.create_connection((str(ip), self.port), timeout=self.timeout)
                break
            except OSError:
                if i == min(2, len(addresses)) - 1:
                    raise
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


def _request(url: str, headers: dict, deadline: float, limit: int):
    target = urlsplit(url)
    conn = _PublicHTTPS(
        target.hostname,
        timeout=min(5, deadline - time.monotonic()),
        context=ssl.create_default_context(),
    )
    try:
        conn.request(
            "GET", target.path + ("?" + target.query if target.query else ""), headers=headers
        )
        response = conn.getresponse()
        meta = {key.lower(): val for key, val in response.getheaders()}
        data = bytearray()
        if response.status == 200:
            while chunk := response.read1(65536):
                data.extend(chunk)
                if len(data) > limit:
                    raise FeedError("Respuesta demasiado grande")
                if time.monotonic() >= deadline:
                    raise TimeoutError()
            decoded = _decode(bytes(data), meta.get("content-encoding", ""), limit)
        else:
            decoded = b""
        return response.status, meta, decoded
    finally:
        conn.close()


def _retry_delay(value: str) -> int:
    if value.isdecimal() and len(value) < 10:
        return int(value)
    date = _date(value)
    return max(0, int((date - datetime.now(UTC)).total_seconds()) + 1) if date else 0


def _get(url: str, headers: dict, deadline: float, limit: int):
    """Únicamente se aceptan redirecciones de barra final de la ruta autorizada."""
    # arXiv limits requests to one every three seconds. Defer a failed
    # request to the next refresh rather than immediately retrying it.
    tries = int(urlsplit(url).hostname in {"rss.arxiv.org", "export.arxiv.org"})
    redirects = 0
    headers.update(
        {
            "User-Agent": f"RadarLector/{__version__} (+https://github.com/Nicolas-ok/radar-ai)",
            "Accept-Encoding": "gzip",
        }
    )
    while time.monotonic() < deadline:
        try:
            status, meta, data = _request(url, headers, deadline, limit)
        except ssl.SSLError as exc:
            raise FeedError("Fallo de verificación TLS") from exc
        except (OSError, http.client.HTTPException, EOFError, zlib.error, ValueError) as exc:
            if not tries:
                tries += 1
                continue
            why = "Tiempo agotado" if isinstance(exc, TimeoutError) else "Fallo de red o lectura"
            raise FeedError(why) from exc
        if status in {301, 302, 303, 307, 308}:
            try:
                target = canonical_url(urljoin(url, meta.get("location", "")))
            except ValueError as exc:
                raise FeedError("Redirección inválida") from exc
            if (
                urlsplit(url).hostname == "rss.arxiv.org"
                or redirects >= 2
                or target.rstrip("/") != url.rstrip("/")
                or target == url
            ):
                raise FeedError("Redirección no autorizada")
            url = target
            redirects += 1
            continue
        if status in (200, 304):
            return status, meta, data
        delay = _retry_delay(meta.get("retry-after", ""))
        if not tries and not delay and status in (502, 503, 504):
            tries += 1
            continue
        raise FeedError(f"HTTP {status}", delay)
    raise FeedError("Tiempo agotado")


def _local(node: ET.Element) -> str:
    return node.tag.rsplit("}", 1)[-1].lower()


def _field(node: ET.Element, *names: str) -> str:
    for name in names:
        for child in node:
            if _local(child) == name:
                value = clean(" ".join(child.itertext()))
                if value:
                    return value
    return ""


def _entry(source: Source, key: str, node: ET.Element) -> tuple[Item, bool]:
    href = next(
        (
            link.get("href") or link.text or ""
            for link in node
            if _local(link) == "link" and link.get("rel", "alternate") == "alternate"
        ),
        "",
    )
    if len(href) > 2048 or re.search(r"[\x00-\x20\x7f]", href.strip()):
        raise ValueError("Enlace inválido")
    url = canonical_url(urljoin(source.url, href.strip()))
    title = _field(node, "title")
    if not title or not url.isascii() or not source.articles.fullmatch(url.split("?")[0]):
        raise ValueError("Entrada sin título o enlace autorizado")
    text = _field(node, "encoded", "content", "description", "summary")
    if source.language:
        short = _field(node, "description", "summary")
        # Prefer a full body when it continues the same lead.
        lead = short.split(" The post ")[0].strip()
        if key not in AUTHORS and not (lead and text.startswith(lead) and len(text) > len(short)):
            text = short or text
        if text.startswith(title):
            text = text[len(title) :].strip()
        text = re.sub(r" +([.,])", r"\1", text[:2400])
    date = _date(_field(node, "published", "pubdate", "date"))
    dated = date is not None
    work_id = None
    version = ""
    name = source.name
    if key in ("arxiv", "arxiv_apps"):
        name = "arXiv"
        work_id = normalize_work(url.split("?")[0])
        if not work_id or not work_id.startswith("arxiv:"):
            raise ValueError("Identidad de arXiv inválida")
        author = _field(node, "creator", "author")
        if author:
            name += " · " + author[:240]
        # El título y la descripción pueden citar otros papers. Sólo identificar la cabecera.
        code = re.escape(work_id[6:])
        match = re.search(
            code + r"(v\d+)\b",
            url + " " + _field(node, "guid", "id") + " " + text[:65],
            re.IGNORECASE,
        )
        version = match[1].lower() if match else ""
        announcement = _field(node, "announce_type").lower()
        if not announcement and (
            match := re.search(r"announce type:\s*([\w-]+)", text[:100], re.IGNORECASE)
        ):
            announcement = match[1].lower()
        # Fecha del anuncio de una revisión o listado cruzado ≠ primer anuncio.
        if not _field(node, "published") and (
            (version and version != "v1") or (announcement and announcement != "new")
        ):
            date = None
        text = re.sub(
            r"^arXiv:\S+\s+(?:Announce Type:\s*\S+\s+)?Abstract:\s*", "", text, flags=re.IGNORECASE
        )
    digest = hashlib.sha256((key + "|" + url + "|" + version).encode()).hexdigest()[:24]
    return Item(digest, name, source.kind, date, url, work_id, title, text, version, key), dated


def date_conflict(item: Item) -> bool:
    """Only first announcements have a comparable identifier month.

    Allow a short delay between submission and announcement at month boundaries.
    Do not date a revision from its identifier.
    """
    if item.version != "v1" or not item.published_at:
        return False
    match = re.fullmatch(r"arxiv:(\d{2})(\d{2})\.\d{4,5}", item.work_id or "")
    if not match:
        return False
    year, month = (int(value) for value in match.groups())
    if not 1 <= month <= 12:
        return True
    start = datetime(2000 + year, month, 1, tzinfo=UTC)
    end = (start + timedelta(days=32)).replace(day=1)
    grace = timedelta(days=3)
    return not start - grace <= item.published_at < end + grace


def _parse(key: str, body: bytes) -> Batch:
    if b"\0" in body or re.search(rb"<!\s*(?:DOCTYPE|ENTITY)\b", body, re.IGNORECASE):
        raise FeedError("XML con declaraciones no admitidas")
    try:
        root = ET.fromstring(body)
    except (ET.ParseError, ValueError, LookupError) as exc:
        raise FeedError("XML ilegible") from exc
    if _local(root) == "rss":
        entries = [n for c in root if _local(c) == "channel" for n in c if _local(n) == "item"]
        if not entries and key in ("arxiv", "arxiv_apps"):
            channels = [c for c in root if _local(c) == "channel"]
            if len(channels) == 1:
                channel = channels[0]
                link = _field(channel, "link").replace("http://", "https://", 1)
                if link == SOURCES[key].url and _date(_field(channel, "pubdate")):
                    return Batch()
    elif _local(root) == "feed":
        entries = [n for n in root if _local(n) == "entry"]
    else:
        raise FeedError("La respuesta no es un canal RSS o Atom")
    batch = Batch(total=len(entries))
    dated = conflicts = 0
    seen = set()
    for node in entries[:3000]:
        try:
            item, has_date = _entry(SOURCES[key], key, node)
        except ValueError:
            continue
        if date_conflict(item):
            conflicts += 1
            continue
        if item.id not in seen:
            seen.add(item.id)
            batch.items.append(item)
            dated += has_date
    if conflicts:
        warning = f"{conflicts} entradas omitidas por fecha incompatible con el identificador"
        if not batch.items:
            raise FeedError(warning)
        batch.warnings.append(warning)
    if not batch.items or not dated:
        raise FeedError("Canal sin entradas fechadas con título y enlace válido")
    if len(batch.items) + conflicts < batch.total:
        batch.warnings.append(f"{batch.total - len(batch.items) - conflicts} entradas omitidas o duplicadas")
    if len(batch.items) > dated:
        batch.warnings.append(f"{len(batch.items) - dated} sin fecha válida")
    return batch


class _Article(HTMLParser):
    """Extraer párrafos de contenido editorial, ignorando navegación y scripts."""

    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self.section = self.exclude = 0
        self.current = None
        self.published = None

    _exclude = (
        "header",
        "footer",
        "nav",
        "aside",
        "script",
        "noscript",
        "style",
        "template",
        "form",
    )

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            properties = dict(attrs)
            if properties.get("property") == "article:published_time":
                self.published = _date(properties.get("content", ""))
        if tag in {"main", "article"}:
            self.section += 1
        if tag in self._exclude:
            self.exclude += 1
        if tag == "p" and self.section and not self.exclude:
            self.current = []

    def handle_endtag(self, tag):
        if tag in {"main", "article"}:
            self.section = max(0, self.section - 1)
        if tag in self._exclude:
            self.exclude = max(0, self.exclude - 1)
        if tag == "p" and self.current is not None:
            self.paragraphs.append(clean("".join(self.current)))
            self.current = None

    def handle_data(self, data):
        if self.current is not None and not self.exclude:
            self.current.append(data)


_TOPIC = re.compile(
    r"\b(?:research|reasoning|learning|evalua\w*|experiments?|neural|ai|agent\w*|"
    r"robot\w*|science|discovery|detect\w*|model\w*|benchmark\w*|inference|math\w*)\b"
)


def _enrich(batch: Batch, deadline: float):
    # Algunas páginas oficiales sólo entregan el copete en el canal.
    now = datetime.now(UTC)
    candidates = [
        i
        for i, item in enumerate(batch.items)
        if (item.kind == "lab" or item.feed in {"hugging_face", "nvidia_dev"})
        and item.published_at
        and timedelta(0)
        <= now - item.published_at
        <= timedelta(hours=72 if item.kind == "lab" else 168)
        and len(item.text) < 600
        and (_TOPIC.search(fold(item.title + " " + item.text)) or item.feed == "nvidia_dev")
    ]
    # Prefer an evaluated scientific result over generic announcements.
    priority = re.compile(
        r"\b(?:experiment\w*|test\w*|scien\w*|molecul\w*|robot\w*|evaluat\w*|trial\w*|benchmark\w*|physic\w*)\b"
    )
    from .preferences import title_topics

    candidates.sort(
        key=lambda i: (
            -bool(batch.items[i].kind == "news" and title_topics(batch.items[i])),
            -len(priority.findall(fold(batch.items[i].text))),
        )
    )
    tried = 0
    for index in candidates[: 4 if candidates and batch.items[candidates[0]].kind == "news" else 2]:
        if time.monotonic() >= deadline:
            break
        item = batch.items[index]
        tried += 1
        try:
            status, _, raw = _get(item.url, {}, deadline, 2_500_000)
            parser = _Article()
            parser.feed(raw.decode("utf-8"))
            parser.close()
            if parser.published and parser.published < item.published_at:
                item = batch.items[index] = replace(item, published_at=parser.published)
            text = " ".join(p for p in parser.paragraphs if len(p) >= 40)
            if status != 200 or len(text) < max(90, len(item.text)):
                raise FeedError("sin texto suficiente")
            if len(text) > 18_000:
                batch.warnings.append("Original limitado a 18 000 caracteres")
            batch.items[index] = replace(item, text=text[:18_000])
        except (FeedError, ValueError, AssertionError) as exc:
            batch.warnings.append(f"Original {item.id[:8]} · {clean(str(exc))[:70]}")
            if isinstance(exc, FeedError) and (exc.retry_after or str(exc) == "HTTP 429"):
                break
    if len(candidates) > tried:
        batch.warnings.append(f"{tried}/{len(candidates)} originales consultados")


def _relay(key, deadline):
    """Fetch public feed metadata only. Never send profile or publisher validators."""
    from urllib.parse import quote

    stream = "feed/" + SOURCES[key].url
    url = "https://feedly.com/v3/streams/contents?streamId=" + quote(stream, safe="") + "&count=15"
    _, _, raw = _get(url, {}, deadline, 8_000_000)
    root = ET.Element("rss")
    channel = ET.SubElement(root, "channel")
    try:
        payload = json.loads(raw)
        if payload["id"] != stream or not isinstance(payload["items"], list):
            raise ValueError
        for row in payload["items"][:15]:
            if row["origin"]["streamId"] != stream:
                raise ValueError
            published = datetime.fromtimestamp(row["published"] / 1000, UTC)
            node = ET.SubElement(channel, "item")
            for tag, value in (
                ("title", row["title"]),
                ("link", row["alternate"][0]["href"]),
                ("pubDate", published.isoformat()),
                ("description", row["summary"]["content"]),
            ):
                if not isinstance(value, str):
                    raise ValueError
                ET.SubElement(node, tag).text = value
    except (ValueError, KeyError, IndexError, TypeError, OverflowError, OSError) as exc:
        raise FeedError("Copia de RSS inválida") from exc
    batch = _parse(key, ET.tostring(root, encoding="utf-8"))
    batch.warnings.append("RSS vía Feedly · HTTP 403")
    return batch


def discussions(key, raw):
    """Keep community links on HN. Never request a user-submitted URL."""
    try:
        rows = json.loads(raw)["hits"]
        if not isinstance(rows, list):
            raise ValueError
    except (KeyError, ValueError, TypeError) as exc:
        raise FeedError("Invalid discussion response") from exc
    batch = Batch(total=len(rows))
    for row in rows[:100]:
        if not isinstance(row, dict):
            continue
        uid = row.get("objectID")
        title = row.get("title")
        if (
            not isinstance(uid, str)
            or not re.fullmatch("[0-9]{1,15}", uid)
            or not isinstance(title, str)
        ):
            continue
        url = "https://news.ycombinator.com/item?id=" + uid
        date = row.get("created_at")
        date = _date(date) if isinstance(date, str) else None
        if not date or not clean(title) or url in batch.interest:
            continue
        points = row.get("points")
        batch.interest[url] = max(0, points) if type(points) is int else 0
        desc = row.get("story_text")
        text = clean(desc)[:2400] if isinstance(desc, str) else ""
        batch.items.append(
            Item(
                "hn-" + uid,
                SOURCES[key].name,
                "news",
                date,
                url,
                None,
                clean(title),
                text,
                feed=key,
            )
        )
    if not batch.items:
        raise FeedError("No dated discussions")
    return batch


def fetch(key: str, etag: str = "", modified: str = "", cached: bool = False) -> Batch:
    if key in COMMUNITY:
        since = int((datetime.now(UTC) - timedelta(days=7)).timestamp())
        url = f"{SOURCES[key].url}?tags={COMMUNITY[key]}&numericFilters=created_at_i%3E%3D{since}&hitsPerPage=100"
        return discussions(key, _get(url, {}, time.monotonic() + 15, 3000000)[2])
    if SOURCES[key].kind == "journal":
        from . import indexes

        return indexes.fetch(key, time.monotonic() + 15)
    headers = {}
    if cached and etag:
        headers["If-None-Match"] = etag
    if cached and modified:
        headers["If-Modified-Since"] = modified
    conditional = bool(headers)
    deadline = time.monotonic() + 15
    try:
        status, meta, data = _get(SOURCES[key].url, headers, deadline, 8_000_000)
    except FeedError as exc:
        if SOURCES[key].relay and str(exc) == "HTTP 403" and not exc.retry_after:
            return _relay(key, deadline)
        raise
    if status == 304:
        if not conditional:
            raise FeedError("HTTP 304 sin copia local válida o validador")
        return Batch(
            etag=meta.get("etag", etag),
            modified=meta.get("last-modified", modified),
            unchanged=True,
        )
    batch = _parse(key, data)
    batch.etag = meta.get("etag", "")
    batch.modified = meta.get("last-modified", "")
    _enrich(batch, deadline)
    return batch


def recent(key: str, now: datetime, *, warnings: list[str] | None = None) -> list[Item]:
    """Una página de la misma selección temática. Nunca redatar revisiones."""
    if key not in ("arxiv", "arxiv_apps"):
        raise ValueError("Canal sin archivo Atom")
    categories = SOURCES[key].url.rsplit("/", 1)[1].split("+")
    query = "+OR+".join("cat:" + category for category in categories)
    url = f"https://export.arxiv.org/api/query?search_query={query}&sortBy=submittedDate&sortOrder=descending&max_results=500"
    status, _, data = _get(url, {}, time.monotonic() + 30, 8_000_000)
    if status != 200:
        raise FeedError("Archivo sin respuesta completa")
    batch = _parse(key, data)
    if warnings is not None:
        warnings.extend(batch.warnings)
    return [
        item
        for item in batch.items
        if item.version == "v1"
        and item.published_at
        and now - timedelta(days=7) <= item.published_at <= now
        and item.text
    ]
