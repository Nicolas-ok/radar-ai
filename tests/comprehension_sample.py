"""Prepare the independent sample, challenge pairs or blinded verification inputs."""

import argparse
import json
import random
from pathlib import Path

from radar.i18n import using
from radar.language import _consistent


def sample(volumes):
    for volume in volumes:
        rows = volume["rows"]
        keys = sorted(rows)
        for quartile in (1, 3):
            url = keys[len(keys) * quartile // 4]
            row = rows[url]
            yield dict(url=url, title=row["title"], passage=row["passage"], baseline=row["ready"])


def probes(rows, controls):
    cases = []
    with using("es"):
        for r in rows:
            for case, claim in controls[r["url"]].items():
                cases.append(
                    dict(r, case=case, claim=claim, consistent=_consistent(claim, r["passage"]))
                )
    random.Random(31).shuffle(cases)
    return cases


def claims(rows, drafts):
    by_id = {r["url"]: r for r in rows}
    for output in drafts:
        if "error" in output:
            continue
        b = output["draft"]
        yield dict(
            by_id[output["url"]],
            case="draft",
            claim=" ".join(b[k] for k in ("title", "summary", "context")),
        )


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--probes", action="store_true")
    mode.add_argument("--drafts", type=Path)
    args = p.parse_args()
    rows = read(args.input)
    if args.probes:
        labels = Path(__file__).with_name("comprehension_controls.json")
        output = probes(rows, json.loads(labels.read_text()))
    elif args.drafts:
        output = claims(rows, read(args.drafts))
    else:
        output = sample(rows)
    for r in output:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
