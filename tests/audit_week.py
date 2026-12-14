"""Replay two saved Atom responses in a fresh archive. No network, votes or inference."""

import argparse
import json
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from radar import feeds
from radar.archive import Archive
from radar.castellano import brief, publishable
from radar.core import RULE_VERSION, parse_time
from radar.editorial import _review
from radar.explore import with_week


def audit(now, paths):
    with closing(Archive(":memory:")) as db:
        for key, path in zip(("arxiv", "arxiv_apps"), paths, strict=True):
            with patch.object(feeds, "_get", return_value=(200, {}, path.read_bytes())):
                db.ingest(feeds.recent(key, now), now)
        today = db.listing("today", now)
        selected = {c.key for c in with_week(db, now, today)[0]}
        for row in db.conn.execute("SELECT key FROM works ORDER BY position"):
            card = db.get(row[0])
            d = card.decision
            p = d.primary
            raw = _review(p)
            accepted = d.status in ("weekly", "eligible")
            b = (brief(d) or {}) if accepted else {}
            ready = accepted and publishable(d)
            full = ready and all(
                b.get(k) for k in ("summary", "use", "context", "limit", "evidence")
            )
            yield dict(
                rule=RULE_VERSION,
                id=p.work_id,
                title=p.title,
                url=p.url,
                scientific=raw.status,
                reason=raw.reasons[0] if raw.reasons else "",
                status=d.status,
                ready=ready,
                full=full,
                specific=bool(b.get("specific")),
                selected=card.key in selected,
                summary=b.get("summary", ""),
                heading=b.get("title", ""),
                use=b.get("use", ""),
                limit=b.get("limit", ""),
                passage=d.passage if accepted else "",
                quotes=b.get("evidence", []),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cutoff", type=parse_time)
    parser.add_argument("paths", type=Path, nargs=2)
    parser.add_argument(
        "--general-only",
        action="store_true",
        help="Medir el aporte de las ramas especializadas por separado.",
    )
    args = parser.parse_args()
    from contextlib import ExitStack

    with ExitStack() as stack:
        if args.general_only:
            stack.enter_context(patch("radar.castellano._application", return_value=None))
            stack.enter_context(patch("radar.castellano._domain_context", lambda d, s, card: card))
        for row in audit(args.cutoff, args.paths):
            print(json.dumps(row, ensure_ascii=False))
