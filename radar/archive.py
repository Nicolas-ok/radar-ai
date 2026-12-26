"""Immutable source snapshots, dated decisions and independent local reader state."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .conditions import revision_text, typography
from .core import DAILY_LIMIT, RULE_VERSION, Decision, EvidenceWindow, Item, parse_time, utc
from .preferences import VERSION, Preferences
from .releases import announced, new_code

BA = ZoneInfo("America/Argentina/Buenos_Aires")

_SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS publications (
    fingerprint TEXT PRIMARY KEY, feed TEXT NOT NULL, raw TEXT NOT NULL, received TEXT NOT NULL,
    work TEXT
);
CREATE INDEX IF NOT EXISTS by_feed ON publications(feed);
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY, work TEXT NOT NULL, made TEXT NOT NULL,
    rule TEXT NOT NULL, detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS audit ON decisions(work, id);
CREATE TABLE IF NOT EXISTS works (
    key TEXT PRIMARY KEY, latest INTEGER REFERENCES decisions(id),
    status TEXT, position INTEGER, published TEXT, approved INTEGER DEFAULT 0,
    changed INTEGER DEFAULT 0, read INTEGER DEFAULT 0, saved INTEGER DEFAULT 0,
    vote INTEGER DEFAULT 0 CHECK(vote BETWEEN -1 AND 1)
);
CREATE TABLE IF NOT EXISTS slots (
    day TEXT NOT NULL, slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND 5),
    work TEXT NOT NULL REFERENCES works(key), PRIMARY KEY(day,slot)
);
CREATE INDEX IF NOT EXISTS by_work ON slots(work);
CREATE TABLE IF NOT EXISTS health (feed TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS summaries (
    digest TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, rule TEXT NOT NULL, result TEXT NOT NULL
);
PRAGMA user_version=1;
COMMIT;
"""


_V2 = """
BEGIN IMMEDIATE;
CREATE INDEX IF NOT EXISTS by_group ON publications(work);
CREATE TABLE IF NOT EXISTS extraction (digest TEXT PRIMARY KEY, packet TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assessments (digest TEXT PRIMARY KEY, result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inference (
    id INTEGER PRIMARY KEY, day TEXT NOT NULL, stage TEXT NOT NULL, work TEXT NOT NULL,
    digest TEXT NOT NULL, started TEXT NOT NULL, state TEXT NOT NULL,
    result TEXT, elapsed INTEGER, input INTEGER, output INTEGER, estimate INTEGER,
    base TEXT, effect TEXT
);
CREATE INDEX IF NOT EXISTS memo ON inference(stage,digest,state);
CREATE INDEX IF NOT EXISTS daily ON inference(day,stage);
CREATE TABLE IF NOT EXISTS changes (
    work TEXT, day TEXT, base TEXT, final TEXT, digest TEXT, PRIMARY KEY(work,day)
);
PRAGMA user_version=2;
COMMIT;
"""


_V3 = f"""
BEGIN IMMEDIATE;
CREATE TABLE expanded_slots (
    day TEXT NOT NULL, slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND {DAILY_LIMIT}),
    work TEXT NOT NULL REFERENCES works(key), PRIMARY KEY(day,slot)
);
INSERT INTO expanded_slots SELECT day,slot,work FROM slots;
DROP TABLE slots;
ALTER TABLE expanded_slots RENAME TO slots;
CREATE INDEX by_work ON slots(work);
PRAGMA user_version=3;
COMMIT;
"""


_V4 = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS ranking (
  day TEXT NOT NULL, slot INTEGER NOT NULL, work TEXT NOT NULL,
  base INTEGER NOT NULL, review_delta INTEGER NOT NULL, preference REAL NOT NULL,
  topics TEXT NOT NULL, policy TEXT NOT NULL, PRIMARY KEY(day,slot)
);
PRAGMA user_version=4;
COMMIT;
"""


_V5 = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS clarity (
    work TEXT NOT NULL, family TEXT NOT NULL, PRIMARY KEY(work,family)
);
PRAGMA user_version=5;
COMMIT;
"""


def stamp(value: datetime) -> str:
    return utc(value).isoformat(timespec="microseconds")


def local_day(value: datetime) -> str:
    return utc(value).astimezone(BA).date().isoformat()


def _unpack(raw: str, uid: str) -> Item:
    obj = json.loads(raw)
    obj.update(published_at=parse_time(obj["published_at"]), id=uid)
    return Item(**obj)


@dataclass(frozen=True)
class Card:
    key: str
    decision: Decision
    read: bool
    saved: bool
    vote: int
    changed: bool
    made: datetime
    rule: str
    reviewed: bool = False
    code_url: str = ""
    code_pending: bool = False
    previous: Item | None = None
    saved_item: Item | None = None

    @property
    def revised_since_save(self):
        old, current = self.saved_item, self.decision.primary
        if not old or not _same_publication(old, current) or old.id == current.id:
            return False
        if self.decision.status == "withdrawn":
            return True
        # Two feeds can typeset the same numbered revision differently.
        if old.version or current.version:
            return bool(old.version and current.version and old.version != current.version)
        return _revision(old, revision_text) != _revision(current, revision_text)


def _revision(item, normalize=typography):
    return normalize(item.title), normalize(item.text), item.version, item.work_id


def _same_publication(old, current):
    if old.work_id or current.work_id:
        return old.work_id == current.work_id
    return bool(current.url and old.url == current.url)


class Archive:
    def __init__(self, path: Path | str, *, personalize=True):
        self.personalize = personalize
        self.semantic_cache = {}
        self.path = path
        self.conn = sqlite3.connect(path, timeout=8, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA journal_mode=WAL")
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            self.conn.executescript(_SCHEMA)
        if version < 2:
            self.conn.executescript(_V2)
        if version < 3:
            self.conn.executescript(_V3)
        if version < 4:
            self.conn.executescript(_V4)
        if version < 5:
            self.conn.executescript(_V5)
        if version < 6:
            self.conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS edition_history (
                    revised TEXT NOT NULL, rule TEXT NOT NULL, day TEXT NOT NULL,
                    slot INTEGER NOT NULL, work TEXT NOT NULL, ranking TEXT
                );
                PRAGMA user_version=6;
                COMMIT;
            """)
        if version < 7:
            # Earlier slots represented candidates. They cannot prove what appeared.
            self.conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS front_pages (
                    id INTEGER PRIMARY KEY, day TEXT NOT NULL, language TEXT NOT NULL,
                    opened TEXT NOT NULL, cards TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS front_day ON front_pages(day, language, id);
                PRAGMA user_version=7;
                COMMIT;
            """)
        if version < 8:
            self.conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS code_releases (
                    paper TEXT PRIMARY KEY, url TEXT NOT NULL,
                    fingerprint TEXT NOT NULL REFERENCES publications(fingerprint),
                    seen INTEGER NOT NULL DEFAULT 0
                );
                PRAGMA user_version=8;
                COMMIT;
            """)
        if version < 9:
            self.conn.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS projects (term TEXT PRIMARY KEY, name TEXT NOT NULL);
                PRAGMA user_version=9;
                COMMIT;
            """)
        if version < 10:
            with self.transaction():
                if not self.conn.execute("SELECT 1 FROM pragma_table_info('works') WHERE name='saved_id'").fetchone():
                    self.conn.execute("ALTER TABLE works ADD COLUMN saved_id TEXT")
                self.conn.execute("PRAGMA user_version=10")
        elif version != 10:
            raise ValueError("El perfil requiere otra versión de RADAR")

    def close(self):
        self.conn.close()

    @contextmanager
    def transaction(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def health(self) -> dict:
        return {k: json.loads(data) for k, data in self.conn.execute("SELECT * FROM health")}

    def has_data(self, feed: str) -> bool:
        return bool(
            self.conn.execute("SELECT 1 FROM publications WHERE feed=? LIMIT 1", (feed,)).fetchone()
        )

    def ingest(self, items: list[Item], now: datetime, health: dict | None = None):
        """Commit responses with their decisions. Never advance a validator alone."""
        from .editorial import _Reading, _review, decide

        with self.transaction():
            self.conn.executemany(
                "INSERT OR REPLACE INTO health VALUES (?,?)",
                [(k, json.dumps(v)) for k, v in (health or {}).items()],
            )
            inserted = 0
            for item in items:
                raw = json.dumps(vars(item), default=stamp, sort_keys=True, ensure_ascii=False)
                uid = hashlib.sha256(raw.encode()).hexdigest()
                inserted += self.conn.execute(
                    "INSERT OR IGNORE INTO publications VALUES (?,?,?,?,NULL)",
                    (uid, item.feed, raw, stamp(now)),
                ).rowcount
            if (
                not inserted
                and not self.conn.execute(
                    """SELECT 1 FROM works w JOIN decisions d ON d.id=w.latest
                       WHERE rule<>? OR (published>made AND published<=?) LIMIT 1""",
                    (RULE_VERSION, stamp(now)),
                ).fetchone()
            ):
                return
            day = local_day(now)
            archive = self.conn.execute(
                "SELECT fingerprint, raw, work FROM publications ORDER BY rowid"
            ).fetchall()
            previous = {uid: key for uid, _, key in archive if key}

            def assess(item):
                digest = RULE_VERSION + ":" + item.id
                hit = self.conn.execute(
                    "SELECT result FROM assessments WHERE digest=?", (digest,)
                ).fetchone()
                if hit:
                    data = json.loads(hit[0])
                    return _Reading(
                        data["status"],
                        tuple(data["reasons"]),
                        tuple(data["signals"]),
                        data["passage"],
                        data["score"],
                        tuple(EvidenceWindow(*w) for w in data.get("windows", ())),
                    )
                r = _review(item)
                self.conn.execute(
                    "INSERT INTO assessments VALUES (?,?)", (digest, json.dumps(vars(r)))
                )
                return r

            decisions = decide(
                [_unpack(raw, uid) for uid, raw, _ in archive], now, assess, include_week=True
            )
            # On a split, preserve user state on the branch containing the
            # publication that originally supplied the key, regardless of rank.
            reserved = set(previous.values())
            owners = {key: uid for uid, key in previous.items() if uid.startswith(key)}
            assigned = set()
            for rank, d in enumerate(decisions):
                ids = sorted(i.id for i in d.members)
                old = sorted(
                    {
                        previous[i]
                        for i in ids
                        if i in previous and owners.get(previous[i], i) in ids
                    }
                    - assigned
                )
                if old:
                    key = old[0]
                else:
                    uid = d.primary.id
                    size = 12
                    while uid[:size] in reserved or uid[:size] in assigned:
                        size += 1
                        if size > len(uid):
                            raise ValueError("No se pudo asignar una identidad única.")
                    key = uid[:size]
                assigned.update(old)
                assigned.add(key)
                self.conn.execute("INSERT OR IGNORE INTO works(key) VALUES (?)", (key,))
                for alias in old[1:]:
                    self._merge(key, alias)
                self.conn.executemany(
                    "UPDATE publications SET work=? WHERE fingerprint=?",
                    [(key, uid) for uid in ids if previous.get(uid) != key],
                )
                self._record(d, key, rank, ids, now)
            self._revalidate(day, now)

    def _revalidate(self, day, now):
        """Keep valid slots in order, archive the old edition before compacting it."""
        from .castellano import publishable

        rows = self.conn.execute(
            "SELECT slot,work FROM slots WHERE day=? ORDER BY slot", (day,)
        ).fetchall()
        if not rows:
            return
        rankings = {
            r["work"]: dict(r)
            for r in self.conn.execute("SELECT * FROM ranking WHERE day=?", (day,))
        }
        keep = []
        for _, key in rows:
            d = self.get(key).decision
            if d.status == "withdrawn" or (
                d.status in {"eligible", "weekly", "follow"} and publishable(d)
            ):
                if key not in keep:
                    keep.append(key)
        if len(keep) == len(rows) and all(
            k not in rankings or rankings[k]["slot"] == i for i, k in rows
        ):
            return
        self.conn.executemany(
            "INSERT INTO edition_history VALUES(?,?,?,?,?,?)",
            [(stamp(now), RULE_VERSION, day, i, k, json.dumps(rankings.get(k))) for i, k in rows],
        )
        self.conn.execute("DELETE FROM slots WHERE day=?", (day,))
        self.conn.execute("DELETE FROM ranking WHERE day=?", (day,))
        keep.sort(key=lambda k: rankings.get(k, {}).get("slot", DAILY_LIMIT + 1))
        for i, k in enumerate(keep, 1):
            self.conn.execute("INSERT INTO slots VALUES(?,?,?)", (day, i, k))
            if k in rankings:
                self.conn.execute(
                    "INSERT INTO ranking VALUES(:day,:slot,:work,:base,:review_delta,:preference,:topics,:policy)",
                    dict(rankings[k], slot=i),
                )

    def _merge(self, key, alias):
        # A later publication can establish a connection between two existing groups.
        row = self.conn.execute("SELECT * FROM works WHERE key=?", (alias,)).fetchone()
        if row:
            self.conn.execute(
                """UPDATE works SET saved_id=CASE WHEN saved=0 THEN ? ELSE saved_id END,
                              saved=max(saved,?), read=max(read,?),
                              vote=CASE WHEN vote=0 THEN ? ELSE vote END WHERE key=?""",
                (row["saved_id"], row["saved"], row["read"], row["vote"], key),
            )
            self.conn.execute("UPDATE slots SET work=? WHERE work=?", (key, alias))
            self.conn.execute("DELETE FROM works WHERE key=?", (alias,))

    def _record(self, d: Decision, key: str, rank: int, ids, now: datetime):
        detail = json.dumps(
            dict(
                primary=d.primary.id,
                members=ids,
                reasons=d.reasons,
                signals=d.signals,
                passage=d.passage,
                windows=d.windows,
                score=d.score,
                status=d.status,
            ),
            ensure_ascii=False,
        )
        prev = self.conn.execute(
            """SELECT d.*, w.read FROM decisions d JOIN works w ON d.id=w.latest
                                    WHERE w.key=?""",
            (key,),
        ).fetchone()
        if prev and prev["detail"] == detail and prev["rule"] == RULE_VERSION:
            self.conn.execute("UPDATE works SET position=? WHERE key=?", (rank, key))
            return
        ref = self.conn.execute(
            "INSERT INTO decisions(work,made,rule,detail) VALUES (?,?,?,?)",
            (key, stamp(now), RULE_VERSION, detail),
        ).lastrowid
        old = json.loads(prev["detail"]) if prev else {}
        changed = bool(old and old["primary"] != d.primary.id)
        if changed and d.primary.feed in ("arxiv", "arxiv_apps"):
            raw = self.conn.execute(
                "SELECT raw FROM publications WHERE fingerprint=?", (old["primary"],)
            ).fetchone()
            if raw:
                previous = _unpack(raw[0], old["primary"])
                if (
                    prev["read"]
                    and d.status != "withdrawn"
                    and (url := new_code(previous, d.primary, d.members))
                ):
                    self.conn.execute(
                        "INSERT OR IGNORE INTO code_releases(paper,url,fingerprint) VALUES (?,?,?)",
                        (d.primary.work_id, url, d.primary.id),
                    )
                changed = _revision(previous) != _revision(d.primary)
        self.conn.execute(
            """UPDATE works SET latest=?, position=?, status=?, published=?,
                          approved=CASE WHEN ?='withdrawn' OR ? THEN ? ELSE max(approved,?) END,
                          changed=max(changed,?) WHERE key=?""",
            (
                ref,
                rank,
                d.status,
                stamp(d.published_at) if d.published_at else None,
                d.status,
                changed,
                d.status in {"eligible", "weekly"},
                d.status in {"eligible", "weekly"},
                changed,
                key,
            ),
        )

    def get(self, key: str) -> Card:
        row = self.conn.execute(
            """SELECT w.*, d.detail, d.rule, d.made FROM works w
                                 JOIN decisions d ON d.id=w.latest WHERE w.key=?""",
            (key,),
        ).fetchone()
        if not row:
            raise ValueError("ID desconocido. Consultá radar stats.")
        data = json.loads(row["detail"])
        members = {
            uid: _unpack(raw, uid)
            for uid, raw in self.conn.execute(
                "SELECT fingerprint,raw FROM publications WHERE work=?", (key,)
            )
        }
        d = Decision(
            members[data["primary"]],
            tuple(members[i] for i in data["members"]),
            data["status"],
            tuple(data["reasons"]),
            tuple(data["signals"]),
            data["passage"],
            data["score"],
            parse_time(row["published"]),
            tuple(EvidenceWindow(*w) for w in data.get("windows", ())),
        )
        # Older profiles may have flagged an identical cross-listing as a correction.
        cross_only = (
            {p.feed for p in members.values()} == {"arxiv", "arxiv_apps"}
            and len({_revision(p) for p in members.values()}) == 1
            and d.status != "withdrawn"
        )
        reviewed = bool(row["approved"] and d.status == "follow")
        code = announced(d.primary) if d.status != "withdrawn" else ""
        pending = bool(
            code
            and self.conn.execute(
                "SELECT 1 FROM code_releases WHERE paper=? AND url=? AND seen=0",
                (d.primary.work_id, code),
            ).fetchone()
        )
        previous = None
        equivalent = False
        if row["changed"] and not cross_only and d.status != "withdrawn":
            # Restrict comparisons to observed primary snapshots of the same work.
            history = self.conn.execute(
                """SELECT json_extract(detail,'$.primary') FROM decisions
                   WHERE work=? AND id<? ORDER BY id DESC""", (key, row["latest"])
            )
            for (uid,) in history:
                old = members.get(uid)
                p = d.primary
                if not old:
                    continue
                if _revision(old, revision_text) == _revision(p, revision_text):
                    equivalent |= (old.title, old.text) != (p.title, p.text)
                    continue
                if _same_publication(old, p):
                    previous = old
                    break
        return Card(
            key,
            d,
            bool(row["read"]),
            bool(row["saved"]),
            row["vote"],
            bool(row["changed"]) and not cross_only and (previous is not None or not equivalent),
            parse_time(row["made"]),
            row["rule"],
            reviewed,
            code,
            pending,
            previous,
            members.get(row["saved_id"]),
        )

    def record_front(self, now, cards, recap):
        """Keep ordered editions, including empty ones, separate from legacy research slots."""
        from .i18n import english

        day, lang = local_day(now), "en" if english() else "es"
        payload = json.dumps([[c.key, c.key in recap] for c in cards])
        with self.transaction():
            last = self.last_front(now)
            if last is None or last["cards"] != payload:
                self.conn.execute(
                    "INSERT INTO front_pages(day,language,opened,cards) VALUES(?,?,?,?)",
                    (day, lang, stamp(now), payload),
                )

    def previous_front_keys(self):
        """Last displayed edition in this language, including earlier days."""
        from .i18n import english

        row = self.conn.execute(
            "SELECT cards FROM front_pages WHERE language=? ORDER BY id DESC LIMIT 1",
            ("en" if english() else "es",),
        ).fetchone()
        return {key for key, _ in json.loads(row[0])} if row else None

    def last_front(self, now):
        from .i18n import english

        return self.conn.execute(
            "SELECT * FROM front_pages WHERE day=? AND language=? ORDER BY id DESC LIMIT 1",
            (local_day(now), "en" if english() else "es"),
        ).fetchone()

    def count_slots(self) -> int:
        return self.conn.execute("SELECT count(*) FROM slots").fetchone()[0]

    def listing(
        self, mode: str, now: datetime, pin: bool = False, adjustments=None, added=None
    ) -> list[Card]:
        with self.transaction() if pin else nullcontext():
            day = local_day(now)
            if mode == "today":
                fixed = [
                    r[0]
                    for r in self.conn.execute(
                        "SELECT work FROM slots WHERE day=? ORDER BY slot", (day,)
                    )
                ]
                adjustments = adjustments or {}
                ranked = self.ranked(now, adjustments) if len(fixed) < DAILY_LIMIT else []
                selected = ranked[: DAILY_LIMIT - len(fixed)]
                extra = [c.key for c, _, _, _ in selected]
                if pin:
                    self.conn.executemany(
                        "INSERT INTO ranking VALUES (?,?,?,?,?,?,?,?)",
                        [
                            (
                                day,
                                i,
                                c.key,
                                c.decision.score,
                                delta,
                                boost,
                                json.dumps(labels),
                                (VERSION if self.personalize else "desactivada") + " · lectura-4",
                            )
                            for i, (c, delta, boost, labels) in enumerate(selected, len(fixed) + 1)
                        ],
                    )
                    for key, (_, digest, uid) in adjustments.items():
                        c = self.get(key)
                        if c.decision.primary.id == uid:
                            self.conn.execute(
                                "INSERT OR REPLACE INTO changes VALUES (?,?,?,?,?)",
                                (
                                    key,
                                    day,
                                    c.decision.status,
                                    "seleccionado" if key in extra else "fuera de portada",
                                    digest,
                                ),
                            )
                            if key in extra and c.decision.status == "follow":
                                self.conn.execute("UPDATE works SET approved=1 WHERE key=?", (key,))
                    if added is not None:
                        added.extend(extra)
                    self.conn.executemany(
                        "INSERT INTO slots VALUES (?,?,?)",
                        [(day, i, k) for i, k in enumerate(extra, len(fixed) + 1)],
                    )
                keys = list(dict.fromkeys(fixed + extra))
            elif mode in ("week", "follow"):
                criteria = "approved=1" if mode == "week" else "status='follow' AND approved=0"
                dates = (
                    "published BETWEEN ? AND ?"
                    if mode == "week"
                    else "(published BETWEEN ? AND ? OR published IS NULL OR published > (SELECT made FROM decisions WHERE id=works.latest))"
                )
                start = stamp(now - timedelta(days=7))
                keys = [
                    r[0]
                    for r in self.conn.execute(
                        f"""
                    SELECT key FROM works WHERE {criteria} AND {dates}
                    ORDER BY position""",
                        (start, stamp(now)),
                    )
                ]
            elif mode == "updates":
                keys = [
                    r[0]
                    for r in self.conn.execute("""
                    SELECT DISTINCT p.work FROM code_releases c
                    JOIN publications p ON p.fingerprint=c.fingerprint
                    JOIN works w ON w.key=p.work
                    WHERE c.seen=0 AND w.read=1 AND w.vote>=0 ORDER BY w.position
                """)
                ]
                return [card for k in keys if (card := self.get(k)).code_pending]
            elif mode in ("saved", "history"):
                criteria = "saved=1" if mode == "saved" else "saved=1 OR read=1"
                keys = [
                    r[0]
                    for r in self.conn.execute(
                        f"SELECT key FROM works WHERE {criteria} ORDER BY published DESC, key"
                    )
                ]
            else:
                raise ValueError("Vista desconocida")
            return [self.get(k) for k in keys]

    def preferences(self):
        if not self.personalize:
            return Preferences([])
        rows = self.conn.execute("""
            SELECT w.key,w.vote,p.raw,p.fingerprint FROM works w
            JOIN decisions d ON w.latest=d.id
            JOIN publications p ON p.fingerprint=json_extract(d.detail,'$.primary')
            WHERE w.vote<>0 AND w.status<>'withdrawn'""")
        return Preferences((key, vote, _unpack(raw, uid)) for key, vote, raw, uid in rows)

    def ranked(self, now, adjustments=None):
        from .castellano import brief, publishable

        prefs = self.preferences()
        results = []
        for c in self.candidates(now, include_follow=bool(adjustments)):
            d = c.decision
            delta, _, uid = (adjustments or {}).get(c.key, (0, "", ""))
            if uid != d.primary.id:
                delta = 0
            if d.status != "eligible" and delta <= 0:
                continue
            if not publishable(d):
                continue
            boost, labels = prefs.adjust(c)
            results.append((c, delta, boost, labels))
        results.sort(key=lambda r: -(r[0].decision.score + r[1] + r[2]))
        if not self.personalize or len(results) < 2:
            return results
        from .preferences import curate, topics

        day = local_day(now)
        fixed = []
        familiar = set(prefs.positive) | set(prefs.negative)
        for date, key in self.conn.execute(
            "SELECT day,work FROM slots WHERE day BETWEEN ? AND ?",
            (local_day(now - timedelta(days=7)), day),
        ):
            labels = topics(self.get(key).decision.primary)
            familiar.update(labels)
            if date == day:
                fixed.append(next(iter(labels), None))
        scores = []
        themes = []
        discoveries = set()
        protected = set()
        for i, (card, delta, boost, _) in enumerate(results):
            d = card.decision
            scores.append(d.score + delta + boost)
            labels = topics(d.primary)
            themes.append(next(iter(labels), None))
            if card.vote < 0 or boost < 0 or d.status != "eligible":
                protected.add(i)
            elif labels and not card.vote and not card.read and not familiar.intersection(labels):
                info = brief(d) or {}
                if info.get("use") and info.get("limit"):
                    discoveries.add(i)
        order = curate(
            scores, themes, DAILY_LIMIT - len(fixed), familiar, discoveries, fixed, protected
        )
        return [results[i] for i in order]

    def candidates(self, now, include_follow=True):
        return [
            self.get(r[0])
            for r in self.conn.execute(
                """
            SELECT key FROM works WHERE (status='eligible' OR (? AND status='follow'))
            AND published BETWEEN ? AND ? AND NOT EXISTS (SELECT 1 FROM slots WHERE work=key)
            ORDER BY position""",
                (include_follow, stamp(now - timedelta(hours=72)), stamp(now)),
            )
        ]

    def action(self, key, name) -> tuple[bool, int, str | None]:
        with self.transaction():
            before = self.get(key)
            if name == "read" and before.code_pending:
                self.conn.execute(
                    "UPDATE code_releases SET seen=1 WHERE paper=?",
                    (before.decision.primary.work_id,),
                )
            ops = {
                "read": ("read", 1),
                "unread": ("read", 0),
                "save": ("saved", not before.saved),
                "useful": ("vote", 1),
                "irrelevant": ("vote", -1),
            }
            col, value = ops[name]
            self.conn.execute(f"UPDATE works SET {col}=? WHERE key=?", (value, key))
            if name == "save":
                uid = None if before.saved else before.decision.primary.id
                self.conn.execute("UPDATE works SET saved_id=? WHERE key=?", (uid, key))
            return before.saved, before.vote, before.saved_item.id if before.saved_item else None

    def restore(self, key, state):
        self.conn.execute("UPDATE works SET saved=?,vote=?,saved_id=? WHERE key=?", (*state, key))

    def related(self, card):
        """Two possible antecedents for manual review, never evidence of novelty."""
        from .editorial import _words

        d = card.decision
        if not d.published_at:
            return []
        title = _words(d.primary.title)
        terms = _words(d.primary.text[:1400])
        matches = []
        for uid, raw, key in self.conn.execute(
            """
            SELECT p.fingerprint,p.raw,w.key FROM works w JOIN decisions d ON d.id=w.latest
            JOIN publications p ON p.fingerprint=json_extract(d.detail,'$.primary')
            WHERE w.published<? AND w.key<>? AND w.status<>'withdrawn'""",
            (stamp(d.published_at), card.key),
        ):
            other = _unpack(raw, uid)
            words = _words(other.title)
            overlap = len(title & words)
            if overlap >= 3 and overlap >= 0.35 * max(len(title), len(words)):
                shared = len(terms & _words(other.text[:1400]))
                if shared >= 7:
                    matches.append((overlap, shared, key, other.title))
        return sorted(matches, reverse=True)[:2]

    @staticmethod
    def _family(info):
        if not info:
            return "original"
        return info.get("family") or ("expanded" if info.get("short") else "excerpt")

    def toggle_clarity(self, key, d):
        from .castellano import brief

        family = self._family(brief(d))
        with self.transaction():
            if self.conn.execute(
                "DELETE FROM clarity WHERE work=? AND family=?", (key, family)
            ).rowcount:
                return False
            self.conn.execute("INSERT INTO clarity VALUES (?,?)", (key, family))
            return True

    def prepare(self, decisions, enabled):
        if not enabled:
            self.semantic_cache.clear()
            return
        from .semantic import retrieve

        pending = [d for d in decisions if d not in self.semantic_cache]
        if pending:
            matches = retrieve(pending)
            self.semantic_cache.update({d: matches.get(d) for d in pending})

    def reading(self, d):
        from .castellano import edition_brief

        info = edition_brief(d)
        if (
            info
            and self.personalize
            and self.conn.execute(
                "SELECT 1 FROM clarity WHERE family=? LIMIT 1", (self._family(info),)
            ).fetchone()
        ):
            if info.get("simple"):
                info["summary"] = info["simple"]
            elif info.get("short"):
                info["title"] = info["short"]
        if info and (key := self.semantic_cache.get(d)):
            from .semantic import enrich

            return enrich(info, key, d.primary)
        return info

    def summary(self, d, conf):
        if conf.qwen and conf.policy == "base":
            from .i18n import english
            from .translation import cached

            if not english() and (result := cached(self, d)):
                return {**(self.reading(d) or {}), **result}
        if conf.policy == "base" or d.status == "withdrawn":
            return None
        from .inference import DRAFT, identity

        digest, _ = identity(d, conf, DRAFT)
        row = self.conn.execute("SELECT result FROM summaries WHERE digest=?", (digest,)).fetchone()
        if not row:
            return None
        from .castellano import edition_brief
        from .language import readable

        result = json.loads(row[0])
        if not readable(result):
            return None
        base = edition_brief(d) or {}
        # Preserve Pliego's index, interpretation and limits with their original sources.
        for key in ("short", "fact", "context", "use", "limit", "measure"):
            if base.get(key):
                result[key] = base[key]
        result["evidence"] = list(dict.fromkeys(result["evidence"] + base.get("evidence", [])))
        from .evidence import grounded

        return result if readable(result) and grounded(d, result) else None
