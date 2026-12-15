"""Optional inference. The base policy owns all hard gates and the daily clock."""

from __future__ import annotations

import hashlib
import json
import re
from contextlib import closing
from contextvars import copy_context
from datetime import UTC, datetime, timedelta
from threading import Thread
from time import monotonic

from . import editorial as rules
from . import language
from .archive import Archive, local_day, stamp
from .core import DAILY_LIMIT, RULE_VERSION, canonical_url, clean, fold, normalize_work
from .i18n import english

REVIEW = "revisión"
DRAFT = "redacción"
ATTEMPTS = "('reservado','ok','fallo','interrumpido')"


def _digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def identity(d, conf, stage):
    p = d.primary
    work = normalize_work(p.work_id) or canonical_url(p.url)
    content = _digest(RULE_VERSION, language.VERSION, work, clean(p.title), clean(p.text))
    output = conf.review_output if stage == REVIEW else conf.draft_output
    return _digest(
        content,
        stage,
        conf.model,
        conf.revision,
        conf.port,
        conf.input_tokens,
        output,
        *(("en",) if stage == DRAFT and english() else ()),
    ), content


def spanish(text):
    return (
        len(
            re.findall(
                r"\b(?:el|la|las|los|del|en|por|para|con|una|un|frente|prueba|datos|evaluamos)\b",
                fold(text),
            )
        )
        >= 4
    )


def extract(db, d, fingerprint):
    row = db.conn.execute("SELECT packet FROM extraction WHERE digest=?", (fingerprint,)).fetchone()
    if row:
        return json.loads(row[0])
    sentences = rules._SPLIT.split(d.primary.text)
    parts = [d.primary.title]
    for i, s in enumerate(sentences):
        t = fold(s)
        if (
            s in d.passage
            or d.passage in s
            or i == 0
            or rules._LIMIT.search(t)
            or rules._DENIAL.search(t)
            or rules._TEST.search(t)
            or rules._COMPARE.search(t)
            or rules._EFFECT.search(t)
            or rules._CONTEXT.search(t)
            or re.search(
                r"\b(?:only|except|however|but|limitation|unless|solo|salvo|pero|aunque)\b", t
            )
        ):
            parts.append(s)
    parts = list(dict.fromkeys(clean(re.sub(r"https?://\S+", "", s)) for s in parts))
    doc = {str(i): s for i, s in enumerate(parts) if s}
    db.conn.execute("INSERT OR IGNORE INTO extraction VALUES (?,?)", (fingerprint, json.dumps(doc)))
    return doc


def _reserve(db, card, stage, conf, digest, estimate, now):
    """A short transaction reserves one attempt, separately for each stage."""
    day = local_day(now)
    limit = conf.reviews if stage == REVIEW else conf.drafts
    output = conf.review_output if stage == REVIEW else conf.draft_output
    sql = db.conn.execute
    with db.transaction():
        sql(
            "UPDATE inference SET state='interrumpido' WHERE state='reservado' AND started<?",
            (stamp(now - timedelta(seconds=125)),),
        )
        prev = sql(
            """SELECT state,result FROM inference WHERE digest=? AND state IN ('reservado','ok')
                    ORDER BY id DESC LIMIT 1""",
            (digest,),
        ).fetchone()
        status = "reservado"
        if prev:
            status = "caché" if prev[0] == "ok" else "en curso"
        elif estimate > conf.input_tokens or output < 1:
            status = "sin espacio"
        elif (
            sql(
                f"SELECT count(*) FROM inference WHERE day=? AND stage=? AND state IN {ATTEMPTS}",
                (day, stage),
            ).fetchone()[0]
            >= limit
        ):
            status = "sin presupuesto"
        elif sql(
            """SELECT 1 FROM inference WHERE state='fallo' AND started>? AND stage=? LIMIT 1""",
            (stamp(now - timedelta(minutes=10)), stage),
        ).fetchone():
            status = "en espera"
        ref = sql(
            """INSERT INTO inference(day,stage,work,digest,started,state,estimate,base)
                 VALUES (?,?,?,?,?,?,?,?)""",
            (day, stage, card.key, digest, stamp(now), status, estimate, card.decision.status),
        ).lastrowid
        if status == "reservado":
            return ref, None
        return None, json.loads(prev[1]) if status == "caché" else None


def ask(db, card, stage, conf, now):
    d = card.decision
    review = stage == REVIEW
    if conf.policy == "base" or d.status == "withdrawn" or (review and conf.policy != "hibrido"):
        return None
    digest, fp = identity(d, conf, stage)
    doc = extract(db, d, fp)
    if not review:
        from .castellano import edition_brief

        base = edition_brief(d)
        if base and base.get("use"):
            doc = {**doc, "guia": base["summary"]}
    # Conservative UTF-8 byte envelope, including instructions and schema. Actual
    # token counts come exclusively from the model server.
    estimate = (
        len(json.dumps(language.payload(doc, conf, review), ensure_ascii=False).encode()) + 128
    )
    ref, result = _reserve(db, card, stage, conf, digest, estimate, now)
    if ref is None:
        return result
    usage = {}
    start = monotonic()
    result = language.infer(doc, conf, review, usage)
    elapsed = round((monotonic() - start) * 1000)
    if review and result and result["code"] == "comparable":
        cited = fold(" ".join(doc[i] for i in result["sources"]))
        if not (rules._COMPARE.search(cited) or rules._PAIR.search(cited)) or not re.search(
            r"\d", cited
        ):
            result = None
    with db.transaction():
        db.conn.execute(
            """UPDATE inference SET state=?,result=?,elapsed=?,input=?,output=?,effect=?
                           WHERE id=?""",
            (
                "ok" if result else "fallo",
                json.dumps(result),
                elapsed,
                usage.get("input"),
                usage.get("output"),
                result.get("code", "síntesis") if result else "base",
                ref,
            ),
        )
        if result and not review:
            db.conn.execute(
                "INSERT OR REPLACE INTO summaries VALUES (?,?,?,?)",
                (digest, fp, RULE_VERSION, json.dumps(result)),
            )
    return result


def _ambiguous(d):
    """A narrow near-miss: same metric at two levels but no explicit direction verb."""
    if (
        d.status != "follow"
        or d.primary.kind not in rules.ORIGINALS
        or d.primary.version not in ("", "v1")
    ):
        return False
    t = fold(d.primary.text)
    if (
        len(t.split()) < 20
        or rules._DENIAL.search(t)
        or rules._UNTESTED.search(t)
        or not all(
            pattern.search(t) for pattern in (rules._AI, rules._TEST, rules._TASK, rules._COMPARE)
        )
    ):
        return False
    for sentence in rules._SPLIT.split(t):
        values = re.findall(r"(\d+(?:[.,]\d+)?)\s*%", sentence)
        if len(values) == 2 and rules._COMPARE.search(sentence):
            a, b = map(rules._number, values)
            if abs(a - b) >= max(5, 0.1 * max(a, b)):
                return True
    return False


def select(db, conf, now, live=False):
    """Pin using only fresh candidates. Recheck the clock after optional review."""
    count = db.conn.execute("SELECT count(*) FROM slots WHERE day=?", (local_day(now),)).fetchone()[
        0
    ]
    free = DAILY_LIMIT - count
    adjustments = {}
    if conf.policy == "hibrido" and free:
        pool = db.candidates(now)
        ok = [c for c in pool if c.decision.status == "eligible"]
        profile = db.preferences()

        def score(c):
            return c.decision.score + profile.adjust(c)[0]

        ok.sort(key=score, reverse=True)
        cutoff = score(ok[free - 1]) if len(ok) >= free else 0
        uncertain = [
            c for c in pool if _ambiguous(c.decision) and cutoff <= 18 + profile.adjust(c)[0]
        ]
        if len(ok) > free:
            uncertain.extend(
                c
                for c in ok
                if abs(score(c) - cutoff) <= 2
                and "condición comparable explícita" not in c.decision.signals
            )
        deadline = monotonic() + conf.timeout
        for c in uncertain:
            left = deadline - monotonic()
            if left <= 0:
                db.conn.execute(
                    """INSERT INTO inference(day,stage,work,digest,started,state,base)
                          VALUES (?,?,?,?,?,'sin tiempo',?)""",
                    (
                        local_day(now),
                        REVIEW,
                        c.key,
                        identity(c.decision, conf, REVIEW)[0],
                        stamp(now),
                        c.decision.status,
                    ),
                )
                continue
            from dataclasses import replace

            result = ask(db, c, REVIEW, replace(conf, timeout=left), now)
            if result:
                d = c.decision
                delta = {"comparable": 2, "confuso": -2, "insuficiente": 0}[result["code"]]
                if d.status == "follow":
                    delta = 18 if delta > 0 else 0
                adjustments[c.key] = (delta, identity(d, conf, REVIEW)[0], d.primary.id)
    added = []
    cards = db.listing("today", datetime.now(UTC) if live else now, True, adjustments, added)
    return cards, [c for c in cards if c.key in added]


def drafts(db, cards, conf, now):
    if conf.policy == "base":
        return
    for card in cards:
        current = db.get(card.key)
        d = current.decision
        if (
            d.status == "withdrawn"
            or d.primary.id != card.decision.primary.id
            or spanish(d.primary.text)
        ):
            continue
        ask(db, current, DRAFT, conf, now)


def interactive(db, conf, now):
    cards, added = select(db, conf, now, True)
    # Count reuse once per opening, not once per screen repaint.
    for card in cards:
        if card not in added and db.summary(card.decision, conf):
            db.conn.execute(
                """INSERT INTO inference(day,stage,work,digest,started,state,base)
                    VALUES (?,?,?,?,?,'caché',?)""",
                (
                    local_day(now),
                    DRAFT,
                    card.key,
                    identity(card.decision, conf, DRAFT)[0],
                    stamp(now),
                    card.decision.status,
                ),
            )
    return cards, {c.key: c for c in added}


def write_visible(db, added, conf, now):
    if added and conf.policy != "base":

        def write():
            with closing(Archive(db.path)) as worker:
                drafts(worker, added, conf, now)

        worker = Thread(target=copy_context().run, args=(write,), daemon=True)
        worker.start()
        return worker


def report(db):
    rows = db.conn.execute("""SELECT day,stage,state,input,output,elapsed,estimate FROM inference
                           ORDER BY day DESC,stage""").fetchall()
    groups = {}
    for day, stage, state, inp, out, elapsed, estimate in rows:
        groups.setdefault((day, stage), []).append((state, inp, out, elapsed, estimate))
    for (day, stage), events in groups.items():
        calls = [e for e in events if e[0] in ("reservado", "ok", "fallo", "interrumpido")]
        known = [e for e in calls if e[1] is not None and e[2] is not None]
        tokens = sum(e[1] + e[2] for e in known)
        hits = sum(e[0] == "caché" for e in events)
        errors = sum(e[0] in ("fallo", "interrumpido") for e in calls)
        latencies = [e[3] for e in calls if e[3] is not None]
        measured = sum(latencies) // len(latencies) if latencies else None
        yield {
            "day": day,
            "stage": stage,
            "calls": len(calls),
            "hits": hits,
            "failures": errors,
            "observed": tokens if known else None,
            "unknown": len(calls) - len(known),
            "estimate_limit": sum(e[4] for e in calls),
            "mean_ms": measured,
            "skipped": len(events) - len(calls) - hits,
        }
