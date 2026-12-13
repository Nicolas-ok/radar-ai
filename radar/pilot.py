"""Prueba en un archivo independiente. No asigna cupos ni importa votos."""

import json
import re
import sqlite3
import time
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from .archive import Archive, _unpack, stamp
from .castellano import brief, publishable
from .core import RULE_VERSION, fold, normalize_work
from .editorial import decide
from .feeds import PILOT, FeedError
from .indexes import download
from .settings import Settings
from .sync import health_lines


def signature(title):
    return re.sub(r"[^a-z0-9]", "", fold(title))


def known(path):
    titles, works = set(), set()
    if path.exists():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for title, work in db.execute(
                "SELECT json_extract(raw,'$.title'),json_extract(raw,'$.work_id') FROM publications"
            ):
                titles.add(signature(title))
                if work:
                    works.add(normalize_work(work))
    return titles, works


def contrast(item):
    url = "https://api.crossref.org/works/" + quote(item.work_id[4:], safe="")
    record = json.loads(download(url, time.monotonic() + 6))["message"]
    if normalize_work(record["DOI"]) != item.work_id or signature(record["title"][0]) != signature(
        item.title
    ):
        return "revisar identidad"
    return "coinciden título y DOI"


def run(home, offline, update):
    path = home / "pilot"
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    conf = Settings(tuple(PILOT))
    with closing(Archive(path / "radar.sqlite3", personalize=False)) as db:
        before = db.health()
        if not offline:
            note = update(path, db, conf)
            if note:
                print(note)
        health = db.health()
        print("RADAR · Piloto de fuentes · últimas 72 horas")
        print(*health_lines(db, conf), sep="\n")
        if not any(row.get("valid") for row in health.values()):
            return 1
        now = datetime.now(UTC)
        items = [
            _unpack(raw, uid)
            for raw, uid in db.conn.execute(
                "SELECT raw,fingerprint FROM publications WHERE json_extract(raw,'$.published_at') BETWEEN ? AND ?",
                (stamp(now - timedelta(hours=72)), stamp(now)),
            )
        ]
        titles, works = known(home / "radar.sqlite3")
        counts = Counter()
        reasons = Counter()
        db.conn.execute(
            "CREATE TABLE IF NOT EXISTS pilot_checks (doi TEXT, title TEXT, result TEXT, checked TEXT, PRIMARY KEY(doi,title))"
        )
        db.conn.execute(
            "CREATE TABLE IF NOT EXISTS pilot_days (day TEXT, rule TEXT, counts TEXT, PRIMARY KEY(day,rule))"
        )
        checks = 0
        for d in decide(items, now):
            if all(i.kind == "news" for i in d.members):
                counts["context"] += 1
                continue
            counts["groups"] += 1
            if any(signature(i.title) in titles or i.work_id in works for i in d.members):
                counts["known"] += 1
                continue
            if d.status != "eligible":
                reasons.update(d.reasons[:1])
                continue
            counts["eligible"] += 1
            item = d.primary
            story = brief(d)
            complete = bool(story and story.get("use") and publishable(d))
            counts["complete"] += complete
            print("\n", story["title"] if complete else "En revisión · " + item.title)
            if complete:
                print(" ", story["summary"])
                print(" ", story["use"])
                if story.get("limit"):
                    print(" ", story["limit"])
            print(" ", item.url)
            if not (item.work_id or "").startswith("doi:"):
                continue
            key = (item.work_id, signature(item.title))
            cached = db.conn.execute(
                "SELECT result FROM pilot_checks WHERE doi=? AND title=?", key
            ).fetchone()
            if cached:
                print("  Crossref ·", cached[0], "· en archivo")
            elif not offline and checks < 3 and health != before:
                checks += 1
                try:
                    result = contrast(item)
                except (FeedError, ValueError, TypeError, KeyError, IndexError, AttributeError):
                    result = "sin confirmación"
                else:
                    db.conn.execute(
                        "INSERT OR REPLACE INTO pilot_checks VALUES (?,?,?,?)",
                        (*key, result, stamp(now)),
                    )
                print("  Crossref ·", result)
        counts["records"] = len(items)
        counts["ok"] = sum(row.get("ok", False) for row in health.values())
        if not offline and health != before:
            db.conn.execute(
                "INSERT OR REPLACE INTO pilot_days VALUES (?,?,?)",
                (now.date().isoformat(), RULE_VERSION, json.dumps(counts)),
            )
        days = db.conn.execute(
            "SELECT count(*) FROM pilot_days WHERE day>=? AND rule=?",
            ((now.date() - timedelta(days=13)).isoformat(), RULE_VERSION),
        ).fetchone()[0]
        print(f"\nDías con consultas en las últimas dos semanas · {days}/14")
        print(
            f"\n{len(items)} registros · {counts['groups']} grupos con original · {counts['context']} notas sin original"
        )
        print(
            f"Coincidencias con el archivo · {counts['known']} · aptos adicionales · {counts['eligible']} · fichas completas antes del cupo · {counts['complete']}"
        )
        for reason, count in reasons.most_common(3):
            print(f"  {count} · {reason}")
        return 0
