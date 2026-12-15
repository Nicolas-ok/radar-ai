"""Session-only refresh. No scheduler or external notification service."""

import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic

from .i18n import tr
from .sync import due


@dataclass(frozen=True)
class Options:
    auto: bool = True
    alerts: bool = False
    context: bool = True

    @classmethod
    def load(cls, home):
        if home is None or not (home / "lector.json").exists():
            return cls()
        data = json.loads((home / "lector.json").read_text(encoding="utf-8"))
        if (
            not isinstance(data, dict)
            or data.keys() - cls.__annotations__.keys()
            or any(type(v) is not bool for v in data.values())
        ):
            raise ValueError("Revisá lector.json")
        return cls(**data)

    def save(self, home):
        if home is not None:
            with NamedTemporaryFile(mode="w", dir=home, delete=False) as f:
                json.dump(asdict(self), f)
            os.replace(f.name, home / "lector.json")


def notify():
    # Never interpolate published text into a script or expose private topics.
    message = tr(
        "Nuevo hallazgo afín en la edición semanal",
        "New finding that matches your interests in this week's edition",
    )
    if sys.platform == "darwin":
        command = [
            "/usr/bin/osascript",
            "-e",
            f'display notification "{message}" with title "RADAR"',
        ]
    elif sys.platform.startswith("linux"):
        command = ["notify-send", "RADAR", message]
    else:
        command = None
    if command:
        try:
            subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
                check=True,
            )
            return
        except (OSError, subprocess.SubprocessError):
            pass
    print("\a", end="", flush=True)


def candidates(db, now):
    return {c.key for c in db.candidates(now, include_follow=False)}


def highlight(db, now, previous):
    for card, _, boost, _ in db.ranked(now)[:3]:
        if card.key not in previous and boost > 0 and card.decision.score >= 15:
            return True
    return False


class Refresh:
    def __init__(self, db, conf, offline, now):
        self.db, self.conf, self.offline = db, conf, offline
        self.home = None if str(db.path) == ":memory:" else Path(db.path).parent
        self.options = Options.load(self.home)
        self.task = None
        self.next_check = 0
        self.started = monotonic()
        self.baseline = {}
        self.version = self.revision()
        self.previous = set() if offline else candidates(db, now)

    def progress(self, health):
        checked = sum(
            bool(attempt := health.get(key, {}).get("attempt")) and attempt != previous
            for key, previous in self.baseline.items()
        )
        return checked, len(self.baseline)

    def revision(self):
        return self.db.conn.execute("PRAGMA data_version").fetchone()[0]

    def tick(self, now, manual=False):
        from .cli import _background

        if self.offline and manual:
            return False, tr("Sin conexión · solo archivo local", "Offline · local archive only")
        version = self.revision()
        changed = version != self.version
        self.version = version
        note = ""
        if self.task is not None:
            code = self.task.poll()
            if code is None:
                return changed, tr("Actualizando fuentes…", "Updating sources…") if manual else ""
            self.task = None
            changed = True
            note = (
                tr("Consulta finalizada", "Refresh complete")
                if code == 0
                else tr(
                    "Falló la actualización · revisá radar stats",
                    "Update failed · check radar stats",
                )
            )
        if changed and not self.offline:
            if self.options.alerts and highlight(self.db, now, self.previous):
                note = tr(
                    "Nuevo hallazgo afín · Tab → 2 para ver la semana",
                    "New match · Tab → 2 to see this week",
                )
                notify()
            self.previous = candidates(self.db, now)
        if not self.offline and (manual or (self.options.auto and monotonic() >= self.next_check)):
            self.next_check = monotonic() + 60
            if pending := due(self.db, self.conf, now):
                health = self.db.health()
                self.baseline = {k: health.get(k, {}).get("attempt") for k in pending}
                self.started = monotonic()
                self.task = _background()
                note = tr("Actualizando fuentes…", "Updating sources…")
            elif manual:
                note = tr(
                    "No hay consultas pendientes · se respetan los intervalos de cada fuente",
                    "No updates due · each source has its own refresh interval",
                )
        return changed, note
