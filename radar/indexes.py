"""Consultas bibliográficas públicas, con clave opcional para OpenAlex."""

import hashlib
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from .core import Item, clean, normalize_work
from .feeds import SOURCES, Batch, FeedError, _get

QUERY = {
    "materials": '("machine learning" OR "deep learning") AND ("alloy design" OR "material discovery" OR "mechanical properties" OR "manufacturing defects")',
    "robotics": '("machine learning" OR "deep learning" OR "neural network") AND ("robotic manipulation" OR "robot control" OR "autonomous driving" OR "predictive maintenance")',
    "efficiency": '("language model" OR "LLM") AND ("inference cost" OR "memory usage" OR "inference latency")',
}


def abstract(index):
    words = {}
    if not isinstance(index, dict) or not index:
        raise ValueError
    for token, positions in index.items():
        if not isinstance(positions, list) or not positions:
            raise ValueError
        for i in positions:
            if type(i) is not int or not 0 <= i < 10000 or i in words:
                raise ValueError
            words[i] = token
    if max(words) + 1 != len(words):
        raise ValueError
    return " ".join(words[i] for i in range(len(words)))


def doi(value):
    if value and re.fullmatch(
        r"(?:https://doi\.org/)?10\.\d{4,9}/[A-Za-z0-9._;()/:+-]+", value, re.I
    ):
        return normalize_work(value)


def paper(key, url, work, title, text, date, journal):
    title, text = clean(title), clean(text)
    if not title or not text or len(text) > 18000:
        raise ValueError
    uid = hashlib.sha256((key + "|" + url).encode()).hexdigest()[:24]
    return Item(
        uid,
        clean(journal)[:100] or SOURCES[key].name,
        "journal",
        date,
        url,
        work,
        title,
        text,
        feed=key,
    )


def collect(rows, convert):
    batch = Batch(total=len(rows))
    for row in rows:
        try:
            item = convert(row)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if item:
            batch.items.append(item)
    if batch.total > len(batch.items):
        batch.warnings.append(f"{batch.total - len(batch.items)} registros excluidos o incompletos")
    return batch


def openalex(key, data):
    def convert(row):
        if row.get("is_retracted") or row.get("is_paratext"):
            return None
        work = doi(row.get("doi"))
        url = row["id"]
        if not re.fullmatch(r"https://openalex.org/W[0-9]+", url):
            raise ValueError
        if work:
            url = "https://doi.org/" + work[4:]
        date = datetime.strptime(row["publication_date"], "%Y-%m-%d").replace(tzinfo=UTC)
        journal = row["primary_location"]["source"]["display_name"]
        return paper(
            key, url, work, row["title"], abstract(row["abstract_inverted_index"]), date, journal
        )

    payload = json.loads(data)
    batch = collect(payload["results"], convert)
    if payload["meta"]["count"] > batch.total:
        batch.warnings.append("Muestra limitada a 100 artículos")
    return batch


def pubmed(data):
    data = re.sub(
        rb'<!DOCTYPE PubmedArticleSet PUBLIC "[^"<>]+" "https://dtd.nlm.nih.gov/[^"<>]+">',
        b"",
        data,
    )
    if b"\0" in data or re.search(rb"<!\s*(DOCTYPE|ENTITY)", data, re.I):
        raise FeedError("Declaración XML no admitida")
    root = ET.fromstring(data)
    if root.tag != "PubmedArticleSet" or not root.findall("PubmedArticle"):
        raise FeedError("Respuesta de PubMed incompleta")

    def convert(row):
        article = row.find("MedlineCitation/Article")
        types = {x.text for x in article.findall("PublicationTypeList/PublicationType")}
        if "Journal Article" not in types or types.intersection(
            {
                "Review",
                "Systematic Review",
                "Meta-Analysis",
                "Retracted Publication",
                "Retraction of Publication",
                "Editorial",
                "Comment",
                "Published Erratum",
                "Preprint",
            }
        ):
            return None
        pmid = row.findtext("MedlineCitation/PMID")
        if not re.fullmatch("[0-9]+", pmid):
            raise ValueError
        dates = []
        for node in article.findall("ArticleDate") + article.findall(
            "Journal/JournalIssue/PubDate"
        ):
            try:
                month = node.findtext("Month", "")
                m = (
                    int(month)
                    if month.isdigit()
                    else "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(month) + 1
                )
                dates.append(
                    datetime(int(node.findtext("Year")), m, int(node.findtext("Day")), tzinfo=UTC)
                )
            except (ValueError, TypeError, OverflowError):
                continue
        work = doi(row.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']"))
        text = " ".join("".join(x.itertext()) for x in article.findall("Abstract/AbstractText"))
        title = "".join(article.find("ArticleTitle").itertext())
        return paper(
            "pubmed",
            f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            work,
            title,
            text,
            min(dates),
            article.findtext("Journal/Title", ""),
        )

    return collect(root.findall("PubmedArticle"), convert)


def download(url, deadline):
    headers = {}
    if url.startswith("https://api.openalex.org/"):
        token = os.environ.get("OPENALEX_API_KEY", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    status, _, data = _get(url, headers, deadline, 8_000_000)
    if status != 200:
        raise FeedError("Respuesta bibliográfica vacía")
    return data


def fetch(key, deadline):
    today = datetime.now(UTC).date()
    start = today - timedelta(days=3)
    base = SOURCES[key].url
    if key in QUERY:
        url = (
            f"{base}?filter=from_publication_date:{start},to_publication_date:{today},"
            "type:article,has_abstract:true,primary_location.source.type:journal,is_retracted:false,"
            f"title_and_abstract.search:{quote(QUERY[key])}&per_page=100&sort=publication_date:desc"
            "&select=id,doi,title,publication_date,abstract_inverted_index,primary_location,is_retracted,is_paratext"
        )
        try:
            try:
                data = download(url, deadline)
            except FeedError as error:
                delay = error.retry_after or 4
                if str(error) != "HTTP 429" or time.monotonic() + delay + 2 >= deadline:
                    raise
                time.sleep(delay)
                data = download(url, deadline)
            return openalex(key, data)
        except Exception as exc:
            if os.environ.get("OPENALEX_API_KEY"):
                # Keep credentials and response snippets out of health.
                message = str(exc)
                if not isinstance(exc, FeedError) or not re.fullmatch(r"HTTP [0-9]{3}", message):
                    raise FeedError("Error de consulta a OpenAlex") from None
            raise
        finally:
            time.sleep(3)  # Separar las consultas consecutivas al mismo índice.
    term = (
        '("machine learning"[Title/Abstract] OR "artificial intelligence"[Title/Abstract]) AND '
        '("external validation"[Title/Abstract] OR "prospective study"[Title/Abstract]) AND '
        f'("{start:%Y/%m/%d}"[Date - Publication] : "{today:%Y/%m/%d}"[Date - Publication])'
    )
    search = json.loads(
        download(
            base + "esearch.fcgi?db=pubmed&term=" + quote(term) + "&retmode=json&retmax=100",
            deadline,
        )
    )["esearchresult"]
    ids = search["idlist"]
    if not ids and int(search["count"]) == 0:
        return Batch()
    if not ids or len(ids) > 100 or not all(re.fullmatch("[0-9]{1,10}", i) for i in ids):
        raise FeedError("Identificadores de PubMed inválidos")
    time.sleep(0.4)
    batch = pubmed(
        download(base + "efetch.fcgi?db=pubmed&retmode=xml&id=" + ",".join(ids), deadline)
    )
    if int(search["count"]) != batch.total:
        batch.warnings.append(f"{batch.total} de {search['count']} registros recuperados")
    return batch
