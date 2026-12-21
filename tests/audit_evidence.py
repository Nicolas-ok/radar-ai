"""Offline architecture probe. Run on frozen, unpersonalized daily archives only.

python -m tests.audit_evidence /path/to/YYYY-MM-DD.db [...]
Each database is copied to memory. Output has one JSON line per labeled finding.
"""

import argparse
import csv
import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from radar import castellano, discovery, editorial
from radar.archive import Archive
from radar.core import RULE_VERSION, fold
from radar.explore import with_week
from radar.i18n import using


def findings(d):
    """Observe the alternatives before the real extractor takes its maximum."""
    factory = editorial._Reading
    readings = []

    def capture(*args, **kwargs):
        result = factory(*args, **kwargs)
        if result.status == "eligible":
            readings.append(result)
        return result

    with patch.object(editorial, "_Reading", capture):
        winner = editorial._scientific(d.primary)
    if (winner.status, winner.score, winner.passage) != (d.status, d.score, d.passage):
        raise ValueError("Stored decision does not match the current extractor")
    return readings


def stage(d):
    story = castellano.edition_brief(d) or {}
    if not castellano.publishable(d) and not story.get("quote_only"):
        if story.get("uncertain"):
            return "uncertain"
        if story.get("purpose_only"):
            return "purpose"
        return "incomplete"
    if story.get("family") and not story.get("headline"):
        return "headline"
    return "ready"


def select(db, now, today):
    cards, _ = with_week(db, now, today, curated=True, bilingual=True)
    return [c.key for c in cards]


def probe(db, now, card, today, baseline):
    d = card.decision
    candidates = findings(d)
    text = d.primary.text
    start = text.find(d.passage)
    if start < 0 or not d.passage:
        raise ValueError("Cannot locate the decision passage in the source")
    end = start + len(d.passage)
    original = castellano.publishable

    def admit_one(other):
        return other.primary.id == d.primary.id or original(other)

    # Same gate, two intervention points. Neither supplies a hypothetical title.
    with patch.object(castellano, "publishable", admit_one):
        late = select(db, now, today)
        reranked = db.listing("today", now)
        early = select(db, now, reranked)

    alternatives = [
        replace(d, passage=r.passage, reasons=r.reasons, score=r.score, signals=r.signals)
        for r in candidates
        if r.passage != d.passage
    ]
    # This deliberately strips context. It diagnoses parsing only, not safety.
    complete = [line for line in editorial._SPLIT.split(text) if line and line in d.passage]
    isolated = any(stage(replace(d, passage=line)) == "ready" for line in complete)
    terms = discovery._ACTION.findall(fold(d.primary.title + " " + d.passage))
    return dict(
        complete_sentences=len(complete),
        isolated_ready=isolated,
        action_hits=min(2, len(set(terms))),
        rule=RULE_VERSION,
        url=d.primary.url,
        findings=len(candidates),
        length=len(d.passage),
        cut_inside_sentence=end < len(text) and not editorial._SPLIT.match(text, end),
        stage=stage(d),
        alternate_ready=any(stage(other) == "ready" for other in alternatives),
        whole_ready=stage(replace(d, passage=text)) == "ready",
        selected=card.key in baseline,
        late=card.key in late,
        early=card.key in early,
        enters_today=card.key not in {c.key for c in today}
        and card.key in {c.key for c in reranked},
        displaced=len(set(baseline) - set(early)),
    )


def audit(path, labels):
    now = datetime.fromisoformat(path.stem + "T23:59:00+00:00")
    with closing(Archive(":memory:")) as db, using("es"):
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as source:
            source.backup(db.conn)
        if (
            db.conn.execute("SELECT 1 FROM slots LIMIT 1").fetchone()
            or db.conn.execute("SELECT 1 FROM works WHERE vote<>0 OR read<>0 LIMIT 1").fetchone()
        ):
            raise ValueError("Use a fresh unpersonalized snapshot")
        today = db.listing("today", now)
        baseline = select(db, now, today)
        week = {
            c.decision.primary.url: c
            for c in db.listing("week", now)
            if c.decision.status == "eligible"
        }
        for row in labels:
            if row["fecha"] == path.stem:
                result = probe(db, now, week[row["fuente"]], today, baseline)
                yield dict(date=path.stem, label=row["prioridad"], **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", type=Path, nargs="+")
    parser.add_argument(
        "--controls", type=Path, default=Path(__file__).with_name("controls_recovery41.csv")
    )
    args = parser.parse_args()
    with args.controls.open(encoding="utf-8") as source:
        labels = list(csv.DictReader(source))
    dates = {p.stem for p in args.snapshots}
    if len(dates) != len(args.snapshots) or not dates <= {r["fecha"] for r in labels}:
        parser.error("Supply one labeled archive per date")
    for path in args.snapshots:
        for result in audit(path, labels):
            print(json.dumps(result))
