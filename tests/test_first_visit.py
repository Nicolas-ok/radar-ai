import unittest
from unittest.mock import patch

from radar.archive import Archive
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW
from tests.test_ten import eleven


class FirstVisit(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.conf = Settings(("mit",))

    def session(self):
        self.db.ingest(eleven(), NOW)
        return Session(self.db, self.conf, "today", NOW, True, False)

    def test_unread_and_escape(self):
        ui = self.session()
        ui.handle("f")
        ui.frame(80, 24)
        key = ui.card.key
        ui.handle("\r")
        self.assertEqual(ui.card.key, key)
        ui.handle("b")
        self.assertNotIn(key, [c.key for c in ui.cards])
        ui.handle("b")
        self.assertEqual(ui.filter_index, 0)
        self.assertIn(key, [c.key for c in ui.cards])

    def test_empty(self):
        ui = Session(self.db, self.conf, "today", NOW, True, False)
        self.assertIn("python -m radar", ui.frame(80, 24))
        ui.handle("d")
        self.assertIn("deshacer", ui.message)

    def test_sync_while_browsing(self):
        ui = Session(self.db, self.conf, "today", NOW, False, False)
        with patch("radar.cli._background") as launch:
            launch.return_value.poll.return_value = None
            ui.tick()
            self.assertIn("Preparando", ui.frame(80, 24))
            ui.handle("?")
            ui.tick()
            self.assertIn("Atajos", ui.frame(80, 24))
            launch.assert_called_once()

    def test_feedback(self):
        ui = self.session()
        ui.handle("g")
        self.assertIn("deshacer", ui.message)
        ui.handle("d")
        self.assertFalse(ui.card.saved)
        ui.handle("+")
        ui.handle("+")
        ui.handle("d")
        self.assertEqual(ui.card.vote, 0)

    def test_source_return(self):
        ui = self.session()
        ui.handle("j")
        current = ui.card.key
        ui.handle("s")
        self.assertIn("Fuentes", ui.frame(80, 24))
        ui.handle("?")
        ui.handle("b")
        self.assertEqual(ui.view, "sources")
        ui.handle("s")
        self.assertEqual(ui.card.key, current)
        self.assertFalse(ui.card.read)
