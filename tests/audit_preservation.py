"""Re-evaluate a frozen archive in memory and audit every eligible finding."""

import argparse
import csv
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path

from radar.archive import Archive
from radar.castellano import edition_brief
from radar.evidence import observations, supported
from radar.i18n import using
from tests.audit_recovery import compare, snapshot


def audit(path, now, controls, before=None):
    counts = Counter()
    with closing(Archive(":memory:")) as db:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(db.conn)
        db.ingest([], now)
        current = snapshot(db, now)
        if before is not None:
            compare(current, before)
        labels = {
            r["fuente"]: r["prioridad"] for r in controls if r["fecha"] == now.date().isoformat()
        }
        for key in current["eligible"]:
            d = db.get(key).decision
            label = labels.pop(d.primary.url, None)
            if label:
                counts[label] += 1
                if key in current["editions"]["bilingual"]["selected"]:
                    counts[label + "_selected"] += 1
            results = observations(d)
            counts["windows"] += len(d.windows)
            counts["observations"] += len(results)
            counts["multiple"] += len(results) > 1
            for result in results:
                counts["outside_preview"] += result.quote not in d.passage
                counts["measured"] += bool(result.measurements)
                counts["relations"] += len(result.claims)
                counts["invalid"] += sum(not supported(f, d.primary) for f in result.claims)
            for language in ("es", "en"):
                with using(language):
                    story = edition_brief(d) or {}
                citations = story.get("evidence", ())[1:]
                counts["missing_" + language] += sum(
                    not any(result.quote in q and q in d.primary.text for q in citations)
                    for result in results
                )
        if labels:
            raise ValueError("Some controls were not found in the eligible pool")
    return dict(cut=current["cut"], counts=dict(counts), editions=current["editions"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("cut", type=datetime.fromisoformat)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--controls", type=Path)
    args = parser.parse_args()
    if args.cut.tzinfo is None:
        parser.error("Include the UTC offset")
    labels = []
    if args.controls:
        with args.controls.open(encoding="utf-8") as f:
            labels = list(csv.DictReader(f))
    baseline = json.loads(args.before.read_text()) if args.before else None
    print(json.dumps(audit(args.archive, args.cut, labels, baseline), indent=2))
