"""Summarize audit_week JSONL by finding, checking duplicates across captures."""

import argparse
import json
from pathlib import Path


def report(paths):
    records = {}
    for path in paths:
        with path.open(encoding="utf-8") as f:
            for line in f:
                item = json.loads(line)
                if item["id"] in records:
                    raise ValueError(f"Hallazgo repetido en las capturas: {item['id']}")
                records[item["id"]] = item
    if len({r["rule"] for r in records.values()}) != 1:
        raise ValueError("Se requiere una sola versión de reglas y al menos un registro.")
    rows = records.values()
    return dict(
        trabajos=len(records),
        aptos=sum(r["scientific"] == "eligible" for r in rows),
        completas=sum(r["full"] for r in rows),
        seleccionadas=sum(r["selected"] for r in rows),
        completas_sin_cupo=sum(r["full"] and not r["selected"] for r in rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", type=Path, nargs="+")
    print(json.dumps(report(parser.parse_args().paths), ensure_ascii=False))
