"""Compare two reading engines on the same frozen decisions. Never update the source."""

import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from itertools import combinations
from pathlib import Path

from radar.archive import Archive
from radar.castellano import edition_brief, publishable
from radar.core import RULE_VERSION
from radar.discovery import article, similar
from radar.explore import with_week
from radar.i18n import using


def snapshot(db, now):
    week = db.listing("week", now)
    papers = [c for c in week if not article(c.decision) and c.decision.status == "eligible"]
    result = dict(
        rule=RULE_VERSION,
        cut=now.isoformat(),
        candidates=sorted(c.key for c in week),
        eligible=sorted(c.key for c in papers),
        complete=sorted(c.key for c in papers if publishable(c.decision)),
        editions={},
    )
    for mode in ("es", "en", "bilingual"):
        with using("en" if mode == "en" else "es"):
            cards, _ = with_week(
                db, now, db.listing("today", now), curated=True, bilingual=mode == "bilingual"
            )
            titles = {c.key: c.decision.primary.title for c in cards}
            result["editions"][mode] = dict(
                selected=list(titles),
                research=[c.key for c in cards if not article(c.decision)],
                similar_titles=[
                    [a, b] for a, b in combinations(titles, 2) if similar(titles[a], titles[b])
                ],
                unsupported=[
                    c.key
                    for c in cards
                    if c.key in result["eligible"]
                    and not any(
                        q and q != c.decision.primary.title and q in c.decision.primary.text
                        for q in (edition_brief(c.decision) or {}).get("evidence", [])
                    )
                ],
            )
    return result


def compare(current, before):
    if any(current[k] != before[k] for k in ("cut", "candidates", "eligible")):
        raise ValueError("Use the same cut and candidate pool for both snapshots")
    for mode, edition in current["editions"].items():
        old = before["editions"][mode]["selected"]
        edition["added"] = [k for k in edition["selected"] if k not in old]
        edition["displaced"] = [k for k in old if k not in edition["selected"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("cut", type=datetime.fromisoformat)
    parser.add_argument("--before", type=Path)
    args = parser.parse_args()
    if args.cut.tzinfo is None:
        parser.error("Include the time zone in the ISO timestamp")
    with closing(Archive(":memory:")) as db:
        with closing(
            sqlite3.connect(args.archive.resolve().as_uri() + "?mode=ro", uri=True)
        ) as source:
            source.backup(db.conn)
        report = snapshot(db, args.cut)
    if args.before:
        compare(report, json.loads(args.before.read_text()))
    print(json.dumps(report, indent=2))
