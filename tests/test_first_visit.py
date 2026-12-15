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

    def test_first_batch_visible_while_worker_runs(self):
        ui = Session(self.db, self.conf, "today", NOW, False, False)
        with patch("radar.cli._background") as launch:
            launch.return_value.poll.return_value = None
            ui.tick()
            with patch.object(ui.refresh, "revision", return_value=ui.refresh.version + 1):
                self.assertTrue(ui.refresh.tick(NOW)[0])
                self.assertFalse(ui.refresh.tick(NOW)[0])
            launch.assert_called_once()

    def test_cold_sync_commits_news_before_slow_sources(self):
        from unittest.mock import Mock

        from radar import feeds, sync
        from radar.i18n import using

        db = Mock()
        db.health.return_value = {}
        item = eleven()[0]
        with using("en"), patch("radar.feeds.fetch") as fetch:
            fetch.side_effect = lambda k, *args: feeds.Batch([item] if k == "willison" else [])
            sync._run_sync(db, self.conf, NOW, ["mit", "willison"])
        self.assertEqual(db.ingest.call_count, 2)
        self.assertEqual(db.ingest.call_args_list[0].args[0], [item])
        self.assertEqual(db.ingest.call_args_list[1].args[0], [])

    def test_week_is_provisional_during_refresh(self):
        ui = self.session()
        ui.recap = {c.key for c in ui.cards}
        ui.refresh.task = object()
        frame = ui.frame(130, 42)
        self.assertNotIn("sin novedades hoy", frame)
        self.assertIn("actualizando", frame.lower())

    def test_cached_week_does_not_claim_no_news(self):
        ui = self.session()
        ui.recap = {c.key for c in ui.cards}
        self.assertNotIn("sin novedades hoy", ui.frame(130, 42))

    def test_manual_refresh_hint_when_due(self):
        from radar.live import Options

        ui = Session(self.db, self.conf, "today", NOW, False, False)
        ui.refresh.options = Options(auto=False)
        self.assertIn("r actualizar", ui.frame(145, 47))
