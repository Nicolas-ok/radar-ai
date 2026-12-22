import unittest
from dataclasses import replace

from radar.archive import Archive
from radar.discovery import similar
from radar.edition import _insights
from radar.preferences import Preferences
from radar.projects import report, watch
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW
from tests.test_ten import eleven


class Briefing(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.db.ingest(eleven(), NOW)

    def test_visit_stays_stable(self):
        def home():
            ui = Session(self.db, Settings(()), "today", NOW, True, False)
            ui.styled = False
            return ui

        ui = home()
        self.assertNotIn("última visita", ui.frame(120, 36))
        self.db.record_front(NOW, ui.cards[1:], set())
        ui = home()
        for _ in range(2):
            self.assertIn("última visita · 1", ui.frame(120, 36))
        self.assertNotIn("última visita", home().frame(120, 36))

    def test_unread_additions_are_identifiable_until_read(self):
        ui = Session(self.db, Settings(()), "today", NOW, True, False)
        ui.styled = False
        self.assertNotIn("●", ui.frame(80, 24))
        self.db.record_front(NOW, ui.cards[1:2] + ui.cards[3:], set())
        ui = Session(self.db, Settings(()), "today", NOW, True, False)
        ui.styled = False
        frame = ui.frame(80, 24)
        self.assertIn("● Desde tu última visita · 2", frame)
        self.assertIn("01●", frame)
        self.assertIn("03●", frame)
        self.assertNotIn("02●", frame)
        ui.handle("\r")
        ui.handle("b")
        frame = ui.frame(80, 24)
        self.assertNotIn("01●", frame)
        self.assertIn("03●", frame)
        previous = {card.key for card in ui.all_cards}
        reopened = Session(self.db, Settings(()), "today", NOW, True, False)
        reopened.styled = False
        frame = reopened.frame(120, 36)
        # Reading frees a slot for the eleventh story on the next visit.
        additions = [i for i, c in enumerate(reopened.cards, 1) if c.key not in previous]
        self.assertEqual(len(additions), 1)
        self.assertRegex(frame, rf"{additions[0]:02} *●")
        self.assertEqual(frame.count("●"), 2)  # Legend and one story.

    def test_quiet_return_only_on_unfiltered_home(self):
        from radar.i18n import using

        with using("en"):
            ui = Session(self.db, Settings(()), "today", NOW, True, False)
            notice = "No new unread stories since your last visit"
            self.assertNotIn(notice, ui.frame(80, 24))
            ui = Session(self.db, Settings(()), "today", NOW, True, False)
            self.assertIn(notice, ui.frame(80, 24))
            ui.handle("/")
            self.assertNotIn(notice, ui.frame(80, 24))
            ui.handle("ESC")
            ui.handle("f")
            self.assertNotIn(notice, ui.frame(80, 24))

    def test_reposts_and_distinct_changes(self):
        title = "Mica adds offline transcription for local meetings"
        self.assertTrue(similar(title, "Show HN: " + title + " — a look behind the scenes"))
        self.assertFalse(similar(title, title.replace("adds", "removes")))
        self.assertFalse(similar(title + " v1.2", title + " v1.3"))

    def test_context(self):
        card = self.db.listing("today", NOW)[0]
        hint = "La prueba mide la búsqueda, no el entrenamiento."
        fields = _insights(card, [], Preferences([]), {"context": hint})
        self.assertIn(("Por qué importa", hint), fields)
        self.assertNotIn("Qué probar", dict(fields))
        repeated = _insights(card, [], Preferences([]), {"context": hint, "summary": hint})
        self.assertNotIn("Por qué importa", dict(repeated))

    def test_project_history(self):
        from radar.demo import sample

        with sample(NOW) as (items, _):
            item = replace(items[0], title="Copper Bay — " + items[0].title, version="v1")
            self.db.ingest([item], NOW)
            watch(self.db, "Copper Bay")
            self.assertIn("v1", report(self.db, NOW))

    def test_revision_timeline(self):
        from tests.test_code_release import PAPER, revision

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest([PAPER], NOW)
        watch(db, PAPER.title[:80].rsplit(" ", 1)[0])
        db.ingest([revision()], NOW)
        self.assertIn("v1 → v2", report(db, NOW))
