"""Keyboard and navigation for the interactive edition."""

import os
import select
import shutil
import subprocess
import sys
import termios
import tty
import webbrowser
from dataclasses import replace
from datetime import UTC, datetime
from time import monotonic

from . import projects
from .archive import BA, local_day
from .core import fold
from .edition import SECTIONS, article, cover, page_size
from .explore import FILTERS, explain, filtered, vote_feedback, with_week
from .exports import story_text
from .i18n import MONTHS_EN, WEEKDAYS_EN, english, label, tr
from .live import Refresh
from .practice import essentials
from .reader import _empty, _title, original_url
from .sync import MONTHS, due, edition_status, local_time, source_summary


def copy_text(text):
    """Send plain UTF-8 to the local desktop only on an explicit keystroke."""
    if sys.platform == "darwin":
        command = ["/usr/bin/pbcopy"]
    elif os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        command = ["wl-copy"]
    elif os.environ.get("DISPLAY") and shutil.which("xclip"):
        command = ["xclip", "-selection", "clipboard"]
    elif os.environ.get("DISPLAY") and shutil.which("xsel"):
        command = ["xsel", "--clipboard", "--input"]
    else:
        return False
    try:
        subprocess.run(command, input=text.encode(), check=True, timeout=2,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


class Paste:
    """Ignore bracketed paste across reads without blocking refresh or resize."""

    def __init__(self):
        self.tail = None

    def consume(self, fd):
        if self.tail is None:
            self.tail = bytearray()
        while select.select([fd], [], [], 0.02)[0]:
            byte = os.read(fd, 1)
            if not byte:
                return "\x04"
            self.tail.extend(byte)
            del self.tail[:-6]
            if self.tail == b"\x1b[201~":
                self.tail = None
                break
        return ""


def keypress(fd, paste=None):
    if paste is not None and paste.tail is not None:
        return paste.consume(fd)
    first = os.read(fd, 1)
    if first == b"\x1b":
        if not select.select([fd], [], [], 0.04)[0]:
            return "ESC"
        if os.read(fd, 1) not in (b"[", b"O"):
            return ""
        seq = bytearray()
        while select.select([fd], [], [], 0.08)[0]:
            byte = os.read(fd, 1)
            if not byte:
                return ""
            if len(seq) < 32:
                seq.extend(byte)
            if b"@" <= byte <= b"~":
                break
        if seq == b"200~":
            return (paste or Paste()).consume(fd)
        return {b"A": "k", b"B": "j", b"C": "RIGHT", b"D": "LEFT"}.get(bytes(seq), "")
    if first and first[0] >= 194:
        size = 2 if first[0] < 224 else 3 if first[0] < 240 else 4
        while len(first) < size and select.select([fd], [], [], 0.05)[0]:
            extra = os.read(fd, 1)
            if not extra:
                break
            first += extra
    return first.decode("utf-8", "ignore") if first else "\x04"


class Session:
    def __init__(self, db, conf, mode, now, offline, demo):
        self.db, self.conf, self.mode, self.now = db, conf, mode, now
        self.offline, self.demo = offline, demo
        self.elapsed = 0
        self.refresh = Refresh(db, conf, offline, now)
        self.styled = os.environ.get("TERM") != "dumb" and not os.environ.get("NO_COLOR")
        self.view = "list"
        self.undo = []
        self.positions = {}
        self.query = ""
        self.editing = False
        self.project_edit = ""
        self.project_name = ""
        self.project_index = 0
        self.previous_query = ""
        self.search_rows = None
        self.cards = []
        self.idx = self.offset = self.menu = 0
        self.filter_index = 0
        self.pending = {}
        self.alternate = None
        self.editor = None
        self.semantic_worker = None
        self.message = ""
        self.compact_message = ""
        self.previous_front = None if demo else db.previous_front_keys()
        self.until = 0
        self.front_keys = ()
        self.translator = None
        self.translation_keys = ()
        self.front_recap = set()
        self.load()
        self.edition_day = local_day(now)

    @property
    def card(self):
        return self.cards[self.idx] if self.cards else None

    def load(self):
        if self.mode == "profile":
            self.cards = []
        elif (
            self.mode == "today"
            and not self.conf.on_demand
            and not self.offline
            and self.conf.policy != "base"
        ):
            from .inference import interactive

            self.cards, added = interactive(self.db, self.conf, self.now)
            self.pending.update(added)
        else:
            self.cards = self.db.listing(self.mode, self.now, pin=self.mode == "today" and not self.conf.curated)
        self.recap = set()
        if self.mode == "today" and (not self.demo or self.conf.curated):
            self.cards, self.recap = with_week(self.db, self.now, self.cards, curated=self.conf.curated, bilingual=self.conf.bilingual)
        if self.mode == "today":
            self.front_keys = tuple(c.key for c in self.cards)
            self.front_recap = self.recap
            if self.conf.qwen and not (self.demo or self.offline):
                from .translation import schedule

                keys = tuple((c.key, c.decision.primary.id) for c in self.cards)
                if keys != self.translation_keys:
                    self.translation_keys = keys
                    self.translator = schedule(self.db, self.conf, self.cards)
        self.front_pending = self.mode == "today" and not self.demo
        self.all_cards = self.cards
        self.apply_filter()

    def apply_filter(self):
        candidates = self.all_cards
        if self.query.strip():
            needle = fold(self.query.strip())
            if self.search_rows is None:
                if self.mode == "today":
                    front = set(self.front_keys)
                    candidates = candidates + [
                        c for c in self.db.listing("history", self.now) if c.key not in front
                    ]
                self.search_rows = []
                for card in candidates:
                    item = card.decision.primary
                    b = self.summary(card) or {}
                    fields = (item.title, item.source, b.get("title", ""), b.get("summary", ""))
                    self.search_rows.append((card, fold(" ".join(fields))))
            candidates = [c for c, text in self.search_rows if needle in text]
        if not self.editing:
            self.search_rows = None
        self.cards = filtered(self.db, candidates, self.filter_index)
        key = self.positions.get(self.mode)
        self.idx = next(
            (i for i, c in enumerate(self.cards) if c.key == key),
            min(self.idx, max(0, len(self.cards) - 1)),
        )
        if not self.cards and self.view in ("detail", "evidence", "why") and self.mode != "profile":
            self.view = "list"

    def remember(self):
        if self.card and (self.mode != "today" or self.card.key in self.front_keys):
            self.positions[self.mode] = self.card.key

    def say(self, message, compact=""):
        self.message = message
        self.compact_message = compact
        self.until = monotonic() + 4

    def tick(self, manual=False):
        now = datetime.now(UTC)
        rollover = local_day(self.now) != local_day(now)
        self.now = now
        changed, note = self.refresh.tick(now, manual)
        if self.editor is not None and not self.editor.is_alive():
            self.editor = None
            changed = True
        ready = self.semantic_worker is not None and not self.semantic_worker.is_alive()
        if ready:
            self.semantic_worker = None
        expired = bool(self.message) and monotonic() >= self.until
        if expired:
            self.message = ""
        if note:
            self.say(note)
        if rollover and self.mode == "today":
            self.say(
                tr(
                    "Nuevo día · Tab → 1 para abrir la nueva edición",
                    "New day · Tab → 1 for today's edition",
                )
            )
        if changed:
            self.search_rows = None
            self.remember()
            if self.mode == "today" and (
                self.edition_day != local_day(now) or self.conf.policy != "base"
            ):
                self.all_cards = [self.db.get(c.key) for c in self.all_cards]
                self.apply_filter()
            else:
                self.load()
        if not self.cards and self.refresh.task is not None:
            seconds = int(monotonic() - self.refresh.started)
            if seconds != self.elapsed:
                self.elapsed = seconds
                return True
        if self.translator is not None:
            if self.translator.poll() is not None:
                self.translator = None
            return True
        return ready or changed or manual or bool(note) or rollover or expired

    def prepare_reading(self, group):
        if not self.conf.semantic or self.offline or self.demo or self.semantic_worker:
            return
        decisions = [c.decision for c in group if c.decision not in self.db.semantic_cache]
        if decisions:
            from threading import Thread

            # Only immutable decisions go to the worker. No SQLite or UI calls.
            self.semantic_worker = Thread(
                target=self.db.prepare, args=(decisions, True), daemon=True
            )
            self.semantic_worker.start()

    def summary(self, card):
        if self.view == "evidence" and self.conf.qwen and self.conf.policy == "base":
            return self.db.reading(card.decision)
        if self.conf.on_demand and (
            self.view not in ("detail", "evidence") or self.alternate != card.key
        ):
            return self.db.reading(card.decision)
        return self.db.summary(card.decision, self.conf) or self.db.reading(card.decision)

    def toggle_draft(self):
        from .inference import write_visible

        self.offset = 0
        if self.alternate == self.card.key:
            self.alternate = None
            return
        cached = self.db.summary(self.card.decision, self.conf)
        if not cached and self.offline:
            self.say(tr("Sin versión local guardada", "No local draft saved"))
            return
        if not cached and self.editor and self.editor.is_alive():
            self.say(
                tr(
                    "Ollama todavía está redactando otra noticia",
                    "Ollama is still writing another story",
                )
            )
            return
        self.alternate = self.card.key
        if not cached:
            self.editor = write_visible(self.db, [self.card], self.conf, self.now)

    def frame(self, cols, rows):
        from .edition import page_height, profile

        width = max(8, cols - 1)
        message = self.message
        if len(message) > width and self.compact_message:
            message = self.compact_message
        self.size = page_size(rows)
        self.start = self.idx // self.size * self.size
        self.limit = page_height(width, rows)
        if self.view == "menu":
            lines = []
        elif self.view == "list" and self.mode == "profile":
            lines = profile(self.db, self.refresh.options)
        elif self.view == "list":
            header = (
                tr("DEMO · datos ficticios · ", "DEMO · fictional data · ") + local_time(self.now)
                if self.demo
                else (tr("Sin conexión · ", "Offline · ") if self.offline else "")
                + edition_status(self.db, self.conf, self.now)
            )
            if (
                self.mode == "today" and not self.offline and not self.demo
                and not self.refresh.options.auto and self.refresh.task is None
                and due(self.db, self.conf, self.now)
            ):
                header += tr(" · r actualizar", " · r refresh")
            if self.mode == "today" and self.edition_day != local_day(self.now):
                header = (
                    f"Edition for {self.edition_day} · Tab → 1 for today"
                    if english()
                    else f"Edición del {self.edition_day} · Tab → 1 para abrir la de hoy"
                )
            if self.front_pending and not self.filter_index and not self.query:
                self.db.record_front(self.now, self.all_cards, self.recap)
                self.front_pending = False
            group = self.cards[self.start : self.start + self.size]
            self.prepare_reading(group)
            new = (
                [self.pending.pop(c.key) for c in group if c.key in self.pending]
                if self.mode == "today"
                else []
            )
            if new:
                from .inference import write_visible

                write_visible(self.db, new, self.conf, self.now)
            empty = _empty(self.mode, header)
            if not self.cards and self.mode == "today" and not self.demo:
                health = self.db.health()
                if self.refresh.task is not None:
                    header = tr("Preparando la edición", "Preparing your edition")
                    checked, total = self.refresh.progress(health)
                    count = self.db.conn.execute("SELECT COUNT(*) FROM publications").fetchone()[0]
                    empty = tr(
                        f"{checked}/{total} canales consultados · {self.elapsed} s · {count} registros locales. Pulsá s para ver las fuentes.",
                        f"{checked}/{total} channels checked · {self.elapsed} s · {count} local entries. Press s for source details.",
                    )
                elif self.offline and not self.all_cards and not health:
                    empty = tr(
                        "Tu archivo está vacío. Abrí python -m radar con conexión para recibir la primera edición. Para explorar sin internet, usá python -m radar demo.",
                        "Your archive is empty. Run python -m radar online for your first edition or python -m radar demo to try it offline.",
                    )
                elif not self.offline and not any(
                    health.get(key, {}).get("ok") for key in self.conf.active
                ):
                    empty = tr(
                        "No hay una edición disponible. Pulsá s para revisar los canales o r para consultar los pendientes.",
                        "No edition available. Press s to check sources or r to refresh pending channels.",
                    )
                else:
                    from .reader import empty_edition

                    empty = empty_edition(self.db, self.conf, self.now, interactive=True)
            if self.filter_index:
                empty = (
                    tr(
                        "Ya leíste todas las noticias de esta sección.",
                        "You have read every story in this section.",
                    )
                    if self.filter_index == 1 and self.all_cards
                    else tr("Sin coincidencias.", "No matches.")
                ) + tr(
                    " Pulsá b para quitar el filtro o f para cambiarlo.",
                    " Press b to clear the filter or f to change it.",
                )
            if self.query or self.editing:
                empty = (
                    tr(
                        "Sin coincidencias en esta lista. Esc cancela la búsqueda.",
                        "No matches in this list. Esc cancels the search.",
                    )
                    if self.editing
                    else tr(
                        "Sin coincidencias. Pulsá b para quitar la búsqueda.",
                        "No matches. Press b to clear the search.",
                    )
                )
            local = self.now.astimezone(BA)
            weekday = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")[
                local.weekday()
            ]
            return cover(
                group,
                [self.summary(c) for c in group],
                self.mode,
                self.idx,
                len(self.cards),
                header,
                width,
                rows,
                self.styled,
                (
                    "/ "
                    + self.query[-max(1, width - 27) :]
                    + tr("▏  Enter aplicar  Esc salir", "▏  Enter apply  Esc cancel")
                )
                if self.editing
                else message,
                empty,
                self.refresh.options.context,
                self.recap.intersection(c.key for c in self.cards),
                " · ".join(
                    filter(
                        None,
                        (
                            label(FILTERS[self.filter_index]) if self.filter_index else "",
                            f"/ {self.query}" if self.query else "",
                        ),
                    )
                ),
                f"{WEEKDAYS_EN[local.weekday()]} {MONTHS_EN[local.month - 1]} {local.day}, {local.year}"
                if english()
                else f"{weekday} {local.day} {MONTHS[local.month - 1]} {local.year}",
                top_count=len(essentials(self.cards)) if self.mode == "today" else 0,
                tiered=self.mode == "today" and self.conf.curated and not (self.query or self.editing or self.filter_index),
                searching=self.mode == "today" and bool(self.query or self.editing),
                updating=self.refresh.task is not None,
                watches=projects.patterns(self.db),
                preferences=self.db.preferences(),
                first_visit=self.previous_front is None,
                arrivals={
                    c.key for c in self.all_cards
                    if c.key not in self.previous_front and not c.read
                } if self.previous_front is not None and self.mode == "today" else (),
            )
        elif self.view == "projects":
            lines = self.project_lines
        elif self.view == "sources":
            lines = source_summary(self.db, self.conf, self.now, self.refresh.task is not None)
        elif self.view == "why":
            lines = explain(self.db, self.card, _title(self.card, self.summary(self.card)))
        else:
            lines = []
        note = message
        if self.project_edit and not note:
            prompt = tr("Seguir", "Follow") if self.project_edit == "+" else tr("Quitar", "Remove")
            note = f"{prompt} · {self.project_name[-max(1,width-34):]}▏  Enter  Esc"
        contextual_keys = ""
        if not note and self.conf.on_demand and self.view == "detail" and self.card:
            if self.alternate != self.card.key:
                contextual_keys = tr(
                    "a versión Ollama   e evidencia   b volver   ? ayuda   q salir",
                    "a Ollama draft   e evidence   b back   ? help   q quit",
                )
            elif self.db.summary(self.card.decision, self.conf):
                contextual_keys = tr(
                    "Ollama · borrador sin verificar   a versión base   e evidencia   b volver",
                    "Ollama · unverified draft   a base version   e evidence   b back",
                )
            elif self.editor and self.editor.is_alive():
                contextual_keys = tr(
                    "Ollama está redactando…   a Pliego   b volver",
                    "Ollama is writing…   a Pliego   b back",
                )
            else:
                contextual_keys = tr(
                    "Sin borrador disponible · se muestra la versión base   a volver",
                    "No draft available · showing base version   a back",
                )
        project_hint = None
        if self.view == "detail" and self.card and self.card.decision.status != "withdrawn":
            name, followed = self.project_choice()
            if name:
                project_hint = name, followed
        screen, self.offset = article(
            self.view,
            self.card,
            self.summary(self.card) if self.card else None,
            lines,
            width,
            rows,
            self.styled,
            self.offset,
            note,
            self.menu,
            self.mode,
            project_hint=project_hint,
            contextual_keys=contextual_keys,
        )
        return screen

    def switch(self, mode):
        self.remember()
        self.query = ""
        self.mode, self.view = mode, "list"
        self.filter_index = 0
        self.idx = self.offset = 0
        if mode == "today":
            day = local_day(self.now)
            # Navigation is not a refresh. Keep the order, but reload local actions.
            if self.front_keys and self.edition_day == day:
                self.all_cards = [self.db.get(key) for key in self.front_keys]
                self.recap = self.front_recap
                self.apply_filter()
                return
            self.edition_day = day
        self.load()

    def change(self, k):
        if k == "d":
            if not self.undo:
                self.say(tr("No hay cambios para deshacer", "Nothing to undo"))
                return
            key, state = self.undo.pop()
            self.db.restore(key, state)
            self.say(tr("Cambio deshecho", "Change undone"))
        else:
            if not self.card:
                return
            key = self.card.key
            if k in "+-" and self.card.vote == (1 if k == "+" else -1):
                self.say(tr("Ya votaste así", "You already voted that way"))
                return
            state = self.db.action(key, {"g": "save", "+": "useful", "-": "irrelevant"}[k])
            self.undo.append((key, state))
            undo = tr(" · d deshacer", " · d undo")
            if k == "g":
                note = tr("Quitado de guardados", "Removed from saved") if state[0] else tr(
                    "Guardado", "Saved"
                )
                self.say(note + undo)
            else:
                self.say(
                    vote_feedback(self.db, self.card, k) + undo,
                    vote_feedback(self.db, self.card, k, compact=True) + undo,
                )
        if self.mode == "saved":
            self.remember()
            if self.card and self.card.key == key and not self.db.get(key).saved:
                self.view = "list"
            self.load()
        else:
            self.reload_card(key)
            if (self.query or self.filter_index) and self.view == "list":
                self.remember()
                self.apply_filter()

    def reload_card(self, key):
        current = self.db.get(key)
        for group in (self.all_cards, self.cards):
            for i, c in enumerate(group):
                if c.key == key:
                    group[i] = current

    def project_choice(self):
        title = self.card.decision.primary.title
        followed = projects.matches(projects.patterns(self.db), title)
        names = projects.candidates(title)
        if not names:
            return "", False
        name = names[self.project_index % len(names)]
        return name, any(fold(name) == fold(existing) for existing in followed)

    def open_projects(self):
        self.view, self.offset = "projects", 0
        self.project_lines = projects.report(self.db, self.now, interactive=True).splitlines()

    def show_evidence(self):
        if self.view != "evidence":
            self.evidence_origin = self.view, self.offset
        self.view, self.offset = "evidence", 0

    def open_original(self):
        if self.demo:
            self.say(tr(
                "Fuente ficticia · pulsá e para leer el texto de ejemplo.",
                "Fictional source · press e to read the sample text.",
            ))
            return
        url = original_url(self.card)
        if self.offline:
            note = tr("Sin conexión · consultá el enlace.", "Offline · see the link.")
        elif not url:
            note = tr("Enlace no disponible", "Link unavailable")
        elif not url.startswith("https://"):
            note = tr("Solo se abren enlaces HTTPS.", "Only HTTPS links can be opened.")
        else:
            try:
                if webbrowser.open(url):
                    return
            except (OSError, webbrowser.Error):
                pass
            note = tr(
                "No se pudo abrir el navegador · copiá el enlace.",
                "Could not open the browser · copy the link.",
            )
        self.show_evidence()
        self.say(note + tr(" · b volver", " · b back"))

    def handle(self, k):
        if not k:
            return
        if k in ("LEFT", "RIGHT"):
            if self.editing or self.project_edit:
                return
            if self.view == "detail" and self.card and self.card.decision.status != "withdrawn":
                k = "]" if k == "RIGHT" else "["
            else:
                k = "n" if k == "RIGHT" else "p"
        self.message = ""
        enter = k in ("\r", "\n")
        if self.project_edit:
            if enter:
                try:
                    projects.watch(self.db, self.project_name, remove=self.project_edit == "-")
                except ValueError as error:
                    self.say(str(error))
                    return
                self.open_projects()
            elif k in ("\x7f", "\b"):
                self.project_name = self.project_name[:-1]
            elif len(k) == 1 and k.isprintable() and len(self.project_name) < 80:
                self.project_name += k
            if enter or k == "ESC":
                self.project_edit = ""
            return
        if self.editing:
            if k == "ESC":
                self.query = self.previous_query
                self.editing = False
            elif enter:
                self.editing = False
                self.query = self.query.strip()
            elif k in ("\x7f", "\b"):
                self.query = self.query[:-1]
            elif len(k) == 1 and k.isprintable() and len(self.query) < 80:
                self.query += k
            self.idx = 0
            self.apply_filter()
            return
        if k == "m" and self.view == "list" and self.mode != "profile":
            self.open_projects()
            return
        if self.view == "projects":
            if k in ("b", "m", "ESC", "\x7f"):
                self.view, self.offset = "list", 0
            elif k in ("+", "-"):
                self.project_edit, self.project_name = k, ""
            elif k not in "npjk ":
                return
        if k == "/" and self.view == "list" and self.mode != "profile":
            self.remember()
            self.previous_query = self.query
            self.editing = True
            return
        back = k in ("b", "\x7f", "ESC")
        if back and self.query and self.view == "list":
            self.remember()
            self.query = ""
            self.apply_filter()
            return
        if self.view == "menu":
            if back or k == "\t":
                self.view, self.offset = self.previous
            elif k in ("j", "k"):
                self.menu = (self.menu + (1 if k == "j" else -1)) % len(SECTIONS)
            elif enter or k in "12345":
                self.switch(list(SECTIONS)[self.menu if enter else int(k) - 1])
            return
        if k == "\t":
            self.previous = self.view, self.offset
            self.menu = list(SECTIONS).index(self.mode)
            self.view, self.offset = "menu", 0
        elif self.view == "sources" and (back or k == "s"):
            self.view, self.offset = "list", 0
        elif self.view == "list" and k == "s" and self.mode != "profile":
            self.view, self.offset = "sources", 0
        elif self.view == "help" and (back or k == "?"):
            self.view, self.offset = self.help_origin
        elif self.view == "evidence" and (back or k == "e"):
            self.view, self.offset = self.evidence_origin
        elif self.view == "why" and (back or k == "i"):
            self.view, self.offset = self.why_origin
        elif back or (enter and self.view == "detail"):
            if self.view == "list" and self.filter_index:
                self.remember()
                self.filter_index = 0
                self.apply_filter()
            elif self.view == "list" and self.mode != "today":
                self.switch("today")
            else:
                self.view = "list"
                self.offset = 0
                if self.filter_index or self.query:
                    self.remember()
                    self.apply_filter()
        elif k == "?":
            self.help_origin = self.view, self.offset
            self.view, self.offset = "help", 0
        elif (self.view != "list" or self.mode == "profile") and k in "npjk ":
            step = 1 if k in "jk" else self.limit
            self.offset = max(0, self.offset + (step if k in "nj " else -step))
        elif self.view == "help" or (self.view == "sources" and k != "r"):
            return
        elif self.mode == "profile" and k in "arc":
            name = {"a": "alerts", "r": "auto", "c": "context"}[k]
            opt = self.refresh.options
            new = replace(opt, **{name: not getattr(opt, name)})
            new.save(self.refresh.home)
            self.refresh.options = new
            self.say(
                tr("Solo en la demo", "Demo only")
                if self.demo
                else tr("Preferencias guardadas", "Preferences saved")
            )
        elif k == "f" and self.view == "list" and self.mode != "profile":
            self.remember()
            self.filter_index = (self.filter_index + 1) % len(FILTERS)
            self.idx = 0
            self.apply_filter()
        elif k == "i" and self.card:
            if self.view == "evidence":
                return
            self.why_origin = self.view, self.offset
            self.view, self.offset = "why", 0
        elif k == "r":
            self.tick(True)
        elif k in ("t", "[", "]") and self.view == "detail" and self.card:
            if self.card.decision.status == "withdrawn":
                return
            if k != "t":
                self.project_index += 1 if k == "]" else -1
                self.offset = 0
                return
            name, followed = self.project_choice()
            if name:
                projects.watch(self.db, name, remove=followed)
                self.say((tr("Dejaste de seguir ", "Unfollowed ") if followed else tr("Seguís ", "Following ")) + name)
        elif k == "c" and self.view == "detail" and self.card:
            if not self.conf.personalize:
                self.say(tr("Personalización desactivada", "Personalization disabled"))
            elif self.db.toggle_clarity(self.card.key, self.card.decision):
                self.say(
                    tr("Marcada como poco clara · c para deshacer", "Marked as unclear · c to undo")
                )
            else:
                self.say(tr("Se quitó la marca de claridad", "Clarity flag removed"))
            self.offset = 0
        elif k == "y" and self.card and self.view in ("list", "detail", "evidence"):
            if copy_text(story_text(self.card, self.summary(self.card), self.demo)):
                self.say(tr("Nota y fuente copiadas", "Story and source copied"))
            else:
                self.say(tr("Portapapeles no disponible · e para ver la fuente",
                            "Clipboard unavailable · e to view source"))
        elif k == "u" and self.card and self.view in ("list", "detail", "evidence"):
            key = self.card.key
            unread = self.card.read and not self.card.code_pending
            self.db.action(key, "unread" if unread else "read")
            self.reload_card(key)
            if (self.filter_index or self.query) and self.view == "list":
                self.remember()
                self.apply_filter()
            self.say(
                tr("Marcada como sin leer", "Marked unread")
                if unread else tr("Marcada como leída", "Marked read")
            )
        elif k in "g+-d":
            self.change(k)
        elif self.card:
            if self.view == "list" and k in "njpk":
                if k in "np":
                    target = self.start + (self.size if k == "n" else -self.size)
                    if 0 <= target < len(self.cards):
                        self.idx = target
                else:
                    self.idx = max(0, min(len(self.cards) - 1, self.idx + (1 if k == "j" else -1)))
            elif self.view == "list" and (enter or (k.isascii() and k.isdigit())):
                if not enter:
                    number = int(k) or 10
                    if number > min(self.size, len(self.cards) - self.start):
                        return
                    self.idx = self.start + number - 1
                self.db.action(self.card.key, "read")
                self.reload_card(self.card.key)
                self.alternate = None
                self.project_index = 0
                self.view, self.offset = "detail", 0
            elif k == "a" and self.conf.on_demand and self.view == "detail":
                self.toggle_draft()
            elif k == "e":
                self.show_evidence()
            elif k == "o":
                self.open_original()


def run(db, conf, mode, now, offline, demo):
    session = Session(db, conf, mode, now, offline, demo)
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l\033[?2004h", end="")
        last_size = None
        dirty = True
        paste = Paste()
        deadline = 0
        while True:
            if monotonic() >= deadline:
                dirty = session.tick() or dirty
                deadline = monotonic() + 1
            size = shutil.get_terminal_size()
            if dirty or size != last_size:
                print("\033[H\033[2J" + session.frame(*size), end="", flush=True)
                last_size = size
                dirty = False
            if select.select([fd], [], [], 0.25)[0]:
                k = keypress(fd, paste)
                if (k == "q" and not session.editing and not session.project_edit) or k in ("\x04", "\x03"):
                    break
                session.handle(k)
                dirty = True
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        print("\033[?2004l\033[?25h\033[?1049l", end="", flush=True)
    return 0
