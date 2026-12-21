"""Offline counterfactuals for unpersonalized research snapshots. No generated content."""

import argparse
import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from radar import castellano
from radar.archive import Archive
from radar.discovery import article
from radar.i18n import using
from tests.audit_evidence import select, stage


def simulate(db, now, targets):
    original = castellano.publishable
    brief = castellano.edition_brief

    def titled(d, **kwargs):
        story = brief(d, **kwargs)
        if d.primary.url in targets and story and story.get("family") and not story.get("headline"):
            return dict(story, headline=d.primary.title)
        return story

    with (
        patch.object(castellano, "publishable", lambda d: d.primary.url in targets or original(d)),
        patch.object(castellano, "edition_brief", titled),
    ):
        return set(select(db, now, db.listing("today", now)))


def audit(path, controls):
    now = datetime.fromisoformat(path.stem + "T23:59:00+00:00")
    with closing(Archive(":memory:")) as db, using("es"):
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(db.conn)
        if (
            db.conn.execute("SELECT 1 FROM slots LIMIT 1").fetchone()
            or db.conn.execute("SELECT 1 FROM works WHERE vote<>0 OR read<>0 LIMIT 1").fetchone()
        ):
            raise ValueError("Use unpersonalized archives")
        db.ingest([], now)
        papers = {
            c.decision.primary.url: c
            for c in db.listing("week", now)
            if c.decision.status == "eligible" and not article(c.decision)
        }
        labels = {r["fuente"]: r["prioridad"] for r in controls if r["fecha"] == path.stem}
        if labels.keys() != papers.keys():
            raise ValueError("Controls must match the full eligible pool")
        base = set(select(db, now, db.listing("today", now)))
        group = simulate(db, now, {u for u, v in labels.items() if v == "P"})
        for url, card in sorted(papers.items()):
            one = simulate(db, now, {url})
            yield dict(
                url=url,
                stage=stage(card.decision),
                actual=card.key in base,
                individual=card.key in one,
                group=card.key in group,
                individual_loss=len(base - one),
                group_loss=len(base - group),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument(
        "--controls", type=Path, default=Path(__file__).with_name("controls_omissions49.csv")
    )
    args = parser.parse_args()
    with args.controls.open(encoding="utf-8") as source:
        controls = list(csv.DictReader(source))
    for path in sorted(args.archives):
        for row in audit(path, controls):
            print(json.dumps(row), flush=True)
