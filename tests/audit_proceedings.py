"""Offline comparison of two checkouts on the same ACL Anthology XML volumes."""

import json
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree

from radar.archive import Archive
from radar.castellano import edition_brief, publishable
from radar.core import RULE_VERSION, Item, clean
from radar.explore import with_week
from radar.i18n import using


def items(root, volume, when):
    for paper in volume.findall("paper"):
        if paper.find("abstract") is None or paper.find("title") is None:
            continue
        text = clean("".join(paper.find("abstract").itertext()))
        if not text:
            continue
        key = f"{root.attrib['id']}-{volume.attrib['id']}.{paper.attrib['id']}"
        # RADAR uses journal for published primary research. No production imports.
        yield Item(
            key,
            "ACL Anthology",
            "journal",
            when,
            f"https://aclanthology.org/{key}/",
            key,
            clean("".join(paper.find("title").itertext())),
            text,
        )


def audit(path):
    root = ElementTree.parse(path).getroot()
    for volume in root.findall("volume"):
        if not root.attrib["id"].endswith(".findings") and volume.attrib["id"] not in (
            "main",
            "long",
            "short",
        ):
            continue
        now = datetime.fromisoformat(volume.attrib["ingest-date"]).replace(tzinfo=UTC)
        with closing(Archive(":memory:")) as db:
            records = list(items(root, volume, now))
            db.ingest(records, now)
            selected = {c.key for c in with_week(db, now, db.listing("today", now))[0]}
            rows = {}
            for (key,) in db.conn.execute(
                "SELECT key FROM works WHERE status in ('eligible','weekly')"
            ):
                d = db.get(key).decision
                row = {
                    "title": d.primary.title,
                    "ready": publishable(d),
                    "selected": key in selected,
                    "passage": d.passage,
                    "abstract": d.primary.text,
                }
                for lang in ("es", "en"):
                    with using(lang):
                        row[lang] = edition_brief(d) or {}
                rows[d.primary.url] = row
            yield dict(
                rule=RULE_VERSION,
                volume=root.attrib["id"] + "-" + volume.attrib["id"],
                records=len(records),
                works=db.conn.execute("select count(*) from works").fetchone()[0],
                rows=rows,
            )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        for result in audit(Path(name)):
            print(json.dumps(result, ensure_ascii=False))
