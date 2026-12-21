"""Run independent requests concurrently. A refresh never assigns places."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta

from . import feeds, indexes
from .archive import BA, Archive, stamp
from .core import clean, parse_time
from .i18n import MONTHS_EN, english, notice, source_name, tr
from .settings import Settings

MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()


def local_time(date: datetime) -> str:
    local = date.astimezone(BA)
    return (
        f"{MONTHS_EN[local.month - 1]} {local.day} · {local:%H:%M}"
        if english()
        else f"{local.day} {MONTHS[local.month - 1]} · {local:%H:%M}"
    )


def due(db: Archive, conf: Settings, now: datetime) -> list[str]:
    health = db.health()
    if "_sync" in health and parse_time(health["_sync"]["next"]) > now:
        return []
    return [
        name
        for name in conf.active
        if name not in health or parse_time(health[name]["next"]) <= now
    ]


def coverage(db: Archive, conf: Settings, now: datetime) -> str:
    health = db.health()
    sources = [health.get(k, {}) for k in conf.active]
    count = sum(bool(s.get("ok")) for s in sources)
    latest = max((s["valid"] for s in sources if s.get("valid")), default=None)
    when = local_time(parse_time(latest)) if latest else ""
    ratio = f"{count}/{len(sources)} sources" if english() else f"{count}/{len(sources)} fuentes"
    if not count:
        return (f"No update · {ratio}" if english() else f"Sin actualización · {ratio}") + (
            (f" · last success {when}" if english() else f" · última válida {when}") if when else ""
        )
    status = ""
    notices = sum(bool(s.get("warnings")) for s in sources)
    if notices:
        ratio += tr(f" · {notices} con avisos", f" · {notices} with notices")
    if count < len(sources):
        status = tr("Cobertura parcial · ", "Partial coverage · ")
    elif due(db, conf, now):
        status = tr("Caché · ", "Cached · ")
    return f"{when}    {status}{ratio}"


def edition_status(db, conf, now):
    health = db.health()
    if "_sync" in health:
        return tr("Falló la actualización · s fuentes", "Update failed · s sources")
    channels = [health.get(k, {}) for k in conf.active]
    valid = [s for s in channels if s.get("ok")]
    if not valid:
        return coverage(db, conf, now)
    latest = max(parse_time(s["valid"]) for s in valid).astimezone(BA)
    when = (
        latest.strftime("%H:%M")
        if latest.date() == now.astimezone(BA).date()
        else local_time(latest)
    )
    status = tr("Última consulta", "Last sync") if due(db, conf, now) else tr("Actualizado", "Updated")
    count = str(len(valid)) if len(valid) == len(channels) else f"{len(valid)}/{len(channels)}"
    unit = tr("canal", "channel") if count == "1" else tr("canales", "channels")
    return f"{status} {when} · {count} {unit}"


def health_lines(db, conf):
    health = db.health()
    if "_sync" in health:
        yield notice(health["_sync"]["error"])
    for key in conf.active:
        source = feeds.SOURCES[key]
        row = health.get(key)
        if row is None:
            yield (
                f"{source_name(source.name)} · not checked yet"
                if english()
                else f"{source.name} · pendiente de consulta"
            )
            continue
        note = row.get("error") or (
            tr("304 · sin cambios", "304 · unchanged") if row["unchanged"] else "200"
        )
        if row.get("valid"):
            if row.get("total") == 0:
                note += tr(" · sin anuncios", " · no announcements")
            note += (
                f" · {row['count']}/{row['total']} entries · last success {local_time(parse_time(row['valid']))}"
                if english()
                else f" · {row['count']}/{row['total']} entradas"
                f" · última válida {local_time(parse_time(row['valid']))}"
            )
        yield (
            f"{source_name(source.name)} · {notice(note)}"
            if english()
            else f"{source.name} · {note}"
        )
        if row.get("archive_note"):
            yield "  " + notice(row["archive_note"])
        for warning in row.get("warnings", []):
            yield "  " + notice(warning)


def source_summary(db, conf, now, loading):
    """Resumen para el lector. El comando sync conserva el detalle técnico."""
    health = db.health()
    lines = [
        tr("Consultando fuentes…", "Checking sources…") if loading else coverage(db, conf, now),
        "",
        tr("Estado de los canales", "Channel status"),
    ]
    if "_sync" in health:
        lines.insert(1, notice(health["_sync"]["error"]))
    notes = []
    for key in conf.active:
        row = health.get(key)
        name = source_name(feeds.SOURCES[key].name)
        if not row:
            state = tr("pendiente", "Pending")
        elif not row["ok"]:
            state = notice(row.get("error") or "") or tr("sin respuesta", "No response")
            if row.get("valid"):
                notes.append(
                    (
                        f"{name} · last valid copy {local_time(parse_time(row['valid']))}"
                        if english()
                        else f"{name} · última copia válida del {local_time(parse_time(row['valid']))}"
                    )
                )
        elif not row["total"]:
            state = tr("sin anuncios", "No announcements")
        else:
            state = (
                f"{row['count']} of {row['total']} entries"
                if english()
                else f"{row['count']} de {row['total']} entradas"
            )
        lines.append(f"{name} · {state}")
        if row and row.get("archive_note"):
            notes.append(name + " · " + notice(row["archive_note"]))
        if row:
            notes.extend(f"{name} · {notice(note)}" for note in row.get("warnings", []))
    lines.extend(
        [
            "",
            tr("Cómo leer la cobertura", "Understanding coverage"),
            tr(
                "El primer recuento indica cuántos canales respondieron. Las entradas incluyen duplicados y estudios que todavía no pasaron el filtro editorial.",
                "The first count shows how many channels responded. Entries can include duplicates and studies that have not passed editorial review.",
            ),
        ]
    )
    if notes:
        lines.extend(["", tr("Detalle de la consulta", "Request details"), *notes])
    return lines


def synchronize(db: Archive, conf: Settings, now: datetime):
    pending = due(db, conf, now)
    if not pending:
        return
    try:
        _run_sync(db, conf, now, pending)
    except Exception as exc:
        message = f"Falló la sincronización · {type(exc).__name__} · {local_time(now)}"
        failure = {"error": message, "next": stamp(now + timedelta(minutes=15))}
        with db.transaction():
            db.conn.execute(
                "INSERT OR REPLACE INTO health VALUES ('_sync',?)", (json.dumps(failure),)
            )
        raise RuntimeError(message) from exc
    db.conn.execute("DELETE FROM health WHERE feed='_sync'")


def _run_sync(db, conf, now, pending):
    previous = db.health()

    # All OpenAlex jobs run on the same single-worker executor.
    cooldown = max(
        (
            int((parse_time(row["next"]) - now).total_seconds())
            for key, row in previous.items()
            if key in indexes.QUERY and row.get("rate_limited")
        ),
        default=0,
    )

    def fetch_channel(key, *args):
        nonlocal cooldown
        if key in indexes.QUERY and cooldown > 0:
            raise feeds.FeedError("OpenAlex en pausa por límite de consultas", cooldown)
        try:
            return feeds.fetch(key, *args)
        except feeds.FeedError as exc:
            if key in indexes.QUERY and str(exc) == "HTTP 429":
                cooldown = max(900, exc.retry_after)
            raise

    jobs, updates, items = {}, {}, []
    # Start news feeds first on an empty profile. Keep provider quotas separate.
    cold = not any(row.get("valid") for row in previous.values())
    lang = "en" if english() else "es"
    quick = [k for k in pending if cold and k in feeds.DIGEST and feeds.DIGEST[k].language == lang]
    with (
        ThreadPoolExecutor(max_workers=8) as pool,
        ThreadPoolExecutor(max_workers=1) as papers,
        ThreadPoolExecutor(max_workers=1) as bibliography,
    ):
        paper_started = False
        for key in sorted(pending, key=lambda k: k not in quick):
            old = previous.get(key, {})
            cached = bool(old.get("valid")) and db.has_data(key)
            worker = papers if key in ("arxiv", "arxiv_apps") else pool
            if worker is papers:
                if paper_started:
                    papers.submit(time.sleep, 3)
                paper_started = True
            if key in indexes.QUERY:
                worker = bibliography
            jobs[key] = worker.submit(
                fetch_channel, key, old.get("etag", ""), old.get("modified", ""), cached
            )
        early = []
        if quick and len(quick) < len(jobs):
            wait([jobs[k] for k in quick[:2]], timeout=2)
            early = [k for k in quick if jobs[k].done()]
        for key in early + [k for k in pending if k not in early]:
            job = jobs[key]
            row = previous.get(key, {}).copy()
            row.pop("archive_note", None)
            row.pop("rate_limited", None)
            row.update(attempt=stamp(now), unchanged=False)
            try:
                batch = job.result()
            except Exception as exc:
                # A broken parser or socket must not discard a sibling's valid response.
                retry_seconds = max(900, getattr(exc, "retry_after", 0))
                error = clean(str(exc))[:140] or type(exc).__name__
                if key in indexes.QUERY and error == "HTTP 429":
                    row["rate_limited"] = True
                    error = "HTTP 429 · revisá tu cuota o OPENALEX_API_KEY"
                row.update(ok=False, error=error, next=stamp(now + timedelta(seconds=retry_seconds)))
            else:
                interval = timedelta(hours=feeds.SOURCES[key].hours)
                row.update(
                    ok=True,
                    valid=stamp(now),
                    next=stamp(now + interval),
                    error="",
                    unchanged=batch.unchanged,
                    etag=batch.etag,
                    modified=batch.modified,
                )
                if not batch.unchanged:
                    items.extend(batch.items)
                    if batch.interest:
                        row["interest"] = batch.interest
                    row.update(total=batch.total, count=len(batch.items), warnings=batch.warnings)
            updates[key] = row
            if early and key == early[-1] and items:
                # Commit validators and their reviewed articles atomically.
                db.ingest(items, now, updates)
                items = []
    db.ingest(items, now, updates)
    _recover(db, now, updates, curated=conf.curated, bilingual=conf.bilingual)


def _recover(db, now, updates, *, curated=False, bilingual=False):
    """Complemento acotado. Un fallo no invalida los RSS ya guardados."""
    from .core import DAILY_LIMIT
    from .explore import with_week

    for key in ("arxiv", "arxiv_apps"):
        row = updates.get(key)
        if not row or not row["ok"] or (row["total"] and not db.has_data(key)):
            continue
        edition, _ = with_week(db, now, db.listing("today", now), curated=curated, bilingual=bilingual)
        if len(edition) >= DAILY_LIMIT:
            break
        # Keep a single request in flight, including the preceding RSS poll.
        time.sleep(3)
        try:
            warnings = []
            records = feeds.recent(key, now, warnings=warnings)
            if warnings:
                row["warnings"] = [*row.get("warnings", []), *("Archivo semanal · " + w for w in warnings)]
        except (feeds.FeedError, ValueError) as exc:
            row["archive_note"] = "Archivo semanal · " + clean(str(exc))[:90]
            row["next"] = stamp(
                now
                + timedelta(
                    seconds=max(feeds.SOURCES[key].hours * 3600, getattr(exc, "retry_after", 0))
                )
            )
            db.ingest([], now, {key: row})
            break
        known = {
            work
            for (work,) in db.conn.execute(
                "SELECT json_extract(raw,'$.work_id') FROM publications WHERE json_extract(raw,'$.published_at') IS NOT NULL"
            )
        }
        unseen = [item for item in records if item.work_id not in known]
        row["archive_note"] = (
            f"Archivo semanal · {len(unseen)} nuevos registros de {len(records)} primeras versiones recientes"
        )
        db.ingest(unseen, now, {key: row})
