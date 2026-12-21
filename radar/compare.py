"""Explicit, repeatable evaluation on labeled fiction, never on the reader's history."""

from __future__ import annotations

import json
import random
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from time import perf_counter

from . import feeds, inference, settings
from .archive import Archive
from .core import Item, parse_time
from .i18n import english, tr


def batches():
    for name, clock, rows in json.loads(Path(__file__).with_name("benchmarks.json").read_text()):
        now = parse_time(clock)
        items = []
        gold = {}
        for i, (label, kind, title, text) in enumerate(rows):
            key = f"{name}-{i}"
            gold[key] = label
            items.append(
                Item(
                    key,
                    "Equipo regional " + str(i),
                    kind,
                    now - timedelta(hours=i + 1),
                    "https://ejemplo.invalid/" + key,
                    key,
                    title,
                    text,
                )
            )
        items.append(replace(items[0], id="eco", url="https://noticias.invalid", kind="news"))
        yield name, now, items, gold


def _trial(db, conf, now, items, gold):
    positive = {k for k, v in gold.items() if v != "negative"}
    critical = {k for k, v in gold.items() if v == "critical"}
    phases = []
    blind = []
    calls = 0
    for n, label in enumerate(("frío", "repetición", "reapertura", "corrección")):
        clock = now + timedelta(minutes=15 * n)
        start = perf_counter()
        if n == 3:
            batch = [replace(items[0], text=items[0].text + " Solo se evaluó una región.")]
        else:
            batch = items
        db.ingest(batch, clock)
        cards, new = inference.select(db, conf, clock)
        inference.drafts(db, new, conf, clock)
        reports = list(inference.report(db))
        cumulative = sum(r["calls"] for r in reports)
        phases.append((label, cumulative - calls, round(1000 * (perf_counter() - start))))
        calls = cumulative
        if n == 0:
            chosen = [c.decision.primary.work_id for c in cards]
            from .castellano import publishable

            weekly = db.listing("week", clock)
            eligible = {c.decision.primary.work_id for c in weekly}
            unclear = {c.decision.primary.work_id for c in weekly if not publishable(c.decision)}
            shown = set(chosen)
            result = {
                "aciertos": len(shown & positive),
                "falsos_positivos": len(shown - positive),
                "portada": len(chosen),
                "valiosos": len(positive),
                "recuperados": len(eligible & positive),
                "omitidos": len(positive - eligible),
                "sin_cupo": len((positive & eligible) - shown - unclear),
                "sin_redaccion": len((positive & unclear) - shown),
                "criticos_ausentes": len(critical - shown),
                "duplicados": len(chosen) - len(shown),
            }
            for c in cards:
                d = c.decision
                from .castellano import edition_brief

                output = db.summary(d, conf) or edition_brief(d)
                blind.append(
                    {
                        "titulo": output["title"] if output else d.primary.title,
                        "texto": output["summary"] if output else d.passage,
                        "original": d.primary.text,
                        "error_factual": None,
                        "castellano_util": None,
                    }
                )
            negatives = [i for i in items if gold[i.work_id] == "negative"]
            blind.append({"auditoria": random.Random(97).choice(negatives).text, "valioso": None})
        else:
            assert [c.decision.primary.work_id for c in cards] == chosen
    result.update(
        fases=phases,
        etapas=reports,
        intentos=calls,
        tokens=None
        if any(r["unknown"] for r in reports)
        else sum(r["observed"] or 0 for r in reports),
    )
    return result, blind


def run(offline=False):
    home = settings.profile()
    config = (
        settings.load(home, feeds.SOURCES)
        if (settings.config_dir(home) / "config.toml").is_file()
        else settings.Settings(())
    )
    modes = ["base"]
    if config.model and not offline:
        modes.extend(["redaccion", "hibrido"])
    print(
        tr(
            "Comparación sintética · métricas por trabajo",
            "Synthetic comparison · Per-study metrics",
        )
    )
    results = {}
    audit = []
    key = {}
    folder = Path(mkdtemp(prefix="radar-auditoria-"))
    serial = 0
    for name, now, items, gold in batches():
        results[name] = {}
        reviews = []
        for mode in modes:
            conf = replace(config, mode=mode)
            with TemporaryDirectory() as tmp, closing(Archive(Path(tmp) / "trial.db")) as db:
                r, blind = _trial(db, conf, now, items, gold)
            results[name][mode] = r
            reviews.append((mode, blind))
            print(
                (
                    f"{name} · {mode} · precision {r['aciertos']}/{r['portada']} · recall before the limit {r['recuperados']}/{r['valiosos']}"
                    if english()
                    else f"{name} · {mode} · precisión {r['aciertos']}/{r['portada']} · recuperación antes del cupo {r['recuperados']}/{r['valiosos']}"
                )
            )
            print(
                (
                    f"  FP {r['falsos_positivos']} · misses {r['omitidos']} · without draft {r['sin_redaccion']} · over limit {r['sin_cupo']} · critical misses {r['criticos_ausentes']} · duplicates {r['duplicates']}"
                    if english()
                    else f"  FP {r['falsos_positivos']} · omisiones {r['omitidos']} · sin redacción {r['sin_redaccion']} · sin cupo {r['sin_cupo']} · críticos ausentes {r['criticos_ausentes']} · duplicados {r['duplicados']}"
                )
            )
            print(
                tr("  Intentos y latencia · ", "  Attempts and latency · ")
                + " · ".join(f"{p} {calls}/{ms} ms" for p, calls, ms in r["fases"])
            )
            token = str(r["tokens"]) if r["tokens"] is not None else tr("desconocidos", "unknown")
            print(
                tr("  Tokens diarios ", "  Daily tokens ")
                + token
                + (
                    tr(" · incremento sobre base ", " · increase over baseline ") + token
                    if mode != "base"
                    else ""
                )
            )
            if any(e["failures"] or e["skipped"] for e in r["etapas"]):
                print(
                    tr(
                        "  Ejecución degradada · comparación pendiente",
                        "  Degraded run · comparison pending",
                    )
                )
        for i in range(max(len(rows) for _, rows in reviews)):
            for mode, rows in reviews[i % len(reviews) :] + reviews[: i % len(reviews)]:
                if i < len(rows):
                    serial += 1
                    audit.append({"id": serial, **rows[i]})
                    key[serial] = [name, mode]
    if len(modes) == 1:
        print(
            tr(
                "Redacción e híbrido pendientes · hace falta configurar un modelo local y habilitar su uso.",
                "Draft and hybrid modes require an enabled local model.",
            )
        )
    print(
        tr(
            "Errores factuales y utilidad del castellano pendientes de revisión humana.",
            "Accuracy and readability still need human review.",
        )
    )
    for filename, obj in (
        ("revision.json", audit),
        ("clave.json", key),
        ("metricas.json", results),
    ):
        (folder / filename).write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    print(
        (
            f"Blind review and metrics · {folder}"
            if english()
            else f"Revisión a ciegas y métricas · {folder}"
        )
    )
    return 0


def score(folder):
    """Score only explicit boolean ratings. Absent data never pass as correct."""
    folder = Path(folder)
    rows = json.loads((folder / "revision.json").read_text())
    key = json.loads((folder / "clave.json").read_text())
    if not isinstance(rows, list) or not isinstance(key, dict):
        raise ValueError(tr("Formato de revisión inválido", "Invalid review format"))
    groups = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or str(row.get("id")) not in key or str(row["id"]) in seen:
            raise ValueError(
                tr("ID de revisión repetido o desconocido", "Duplicate or unknown review ID")
            )
        uid = str(row["id"])
        seen.add(uid)
        group = groups.setdefault(tuple(key[uid]), {})
        for field in ("error_factual", "castellano_util", "valioso"):
            if field in row:
                values = group.setdefault(field, [])
                if type(row[field]) is bool:
                    values.append(row[field])
                elif row[field] is not None:
                    raise ValueError(
                        tr(
                            "Las respuestas deben ser true, false o null",
                            "Answers must be true, false or null",
                        )
                    )
    from .core import clean

    for label, stats in sorted(groups.items()):
        print(clean(" · ".join(label)))
        for field, values in stats.items():
            print(
                f"  {field} · "
                + (f"{sum(values)}/{len(values)}" if values else tr("Sin datos", "No data"))
            )
    return 0
