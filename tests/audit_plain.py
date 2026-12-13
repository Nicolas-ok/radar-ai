"""Offline editorial coverage report for a saved arXiv RSS or Atom feed."""

import argparse
import json
from collections import Counter
from pathlib import Path

from radar.castellano import brief, publishable
from radar.editorial import decide
from radar.feeds import _parse


def audit(items):
    cutoff = max(i.published_at for i in items if i.published_at)
    decisions = decide(items, cutoff)
    results = []
    for d in decisions:
        if d.status != "eligible":
            continue
        story = brief(d) or {}
        complete = all(story.get(k) for k in ("summary", "context", "use", "limit"))
        results.append(
            dict(
                url=d.primary.url,
                eligible_for_cover=publishable(d),
                complete=complete,
                contextualized=bool(story.get("task")),
                purpose_only=bool(story.get("purpose_only")),
                title=story.get("title"),
                summary=story.get("summary"),
                evidence=story.get("evidence", []),
                literal=all(
                    x in d.primary.text or x == d.primary.title for x in story.get("evidence", [])
                ),
                human_review=None,
            )
        )
    return dict(
        as_of=cutoff.isoformat(),
        works=len(decisions),
        status=Counter(d.status for d in decisions),
        complete=sum(item["complete"] for item in results),
        withheld=sum(not item["eligible_for_cover"] for item in results),
        results=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", type=Path)
    batch = _parse("arxiv", parser.parse_args().feed.read_bytes())
    print(json.dumps(audit(batch.items), indent=2, ensure_ascii=False))
