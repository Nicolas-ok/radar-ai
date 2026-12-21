import io
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path

from radar import demo, reader
from radar.archive import Archive
from radar.i18n import using
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW, ready_dataset


class Release(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.conf = Settings(("willison",))

    def test_empty_is_not_read(self):
        self.db.ingest(ready_dataset(), NOW)
        with redirect_stdout(io.StringIO()) as out:
            reader.show(self.db, self.conf, "today", NOW, False, True, False)
        self.assertNotIn("Ya viste", out.getvalue())
        self.assertIn("week", out.getvalue())
        ui = Session(self.db, self.conf, "today", NOW, True, False)
        self.assertFalse(ui.cards)
        self.assertEqual(self.db.count_slots(), 0)

    def test_real_selection_not_candidates(self):
        with using("en"), demo.sample(NOW) as (items, conf):
            self.db.ingest(items + ready_dataset(), NOW)
            ui = Session(self.db, conf, "today", NOW, True, False)
            ui.frame(120, 40)
            self.assertEqual(len(ui.cards), 6)
            with redirect_stdout(io.StringIO()) as out:
                reader.stats(self.db, conf, NOW)
            printed = out.getvalue().split("Today's IDs for radar why")[1].splitlines()[1:7]
            self.assertEqual([v.split()[0] for v in printed], [c.key for c in ui.cards])
            with redirect_stdout(io.StringIO()) as out:
                reader.why(self.db, ui.card.key, NOW)
            self.assertIn("slot 1", out.getvalue())
            self.assertEqual(self.db.count_slots(), 0)

    def test_migration_preserves_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v6.sqlite"
            db = Archive(path)
            db.ingest(ready_dataset(), NOW)
            c = db.listing("today", NOW, True)[0]
            for action in ("useful", "save", "read"):
                db.action(c.key, action)
            db.close()
            with closing(sqlite3.connect(path)) as conn:
                conn.executescript("ALTER TABLE works DROP COLUMN saved_id; DROP TABLE IF EXISTS front_pages; PRAGMA user_version=6;")
            db = Archive(path)
            self.addCleanup(db.close)
            current = db.get(c.key)
            self.assertTrue(current.read and current.saved and current.vote == 1)
            self.assertEqual(db.conn.execute("PRAGMA user_version").fetchone()[0], 10)
            self.assertIsNone(current.saved_item)
            with redirect_stdout(io.StringIO()) as out:
                reader.why(db, c.key, NOW)
            self.assertNotIn("Presentado el", out.getvalue())

    def test_demo_both_languages_and_sizes(self):
        from radar import feeds

        original = set(feeds.SOURCES)
        for lang in ("es", "en"):
            with using(lang), demo.sample(NOW) as (items, conf), closing(Archive(":memory:")) as db:
                db.ingest(items, NOW)
                ui = Session(db, conf, "today", NOW, True, True)
                self.assertEqual(len(ui.cards), 6)
                self.assertEqual(len(ui.recap), 5)
                for width, height in ((40, 18), (80, 24), (125, 41)):
                    ui.styled = False
                    screen = ui.frame(width, height)
                    self.assertLessEqual(max(map(len, screen.splitlines())), width)
                    self.assertIn("DEMO", screen)
                self.assertIsNone(db.last_front(NOW))
            self.assertEqual(set(feeds.SOURCES), original)

    def test_refresh_counts_only_new_attempts(self):
        from unittest.mock import patch

        from radar.live import Refresh

        refresh = Refresh(self.db, self.conf, False, NOW)
        with (
            patch("radar.cli._background", return_value=object()),
            patch.object(
                self.db,
                "health",
                return_value={"willison": {"attempt": "old", "next": "2020-01-01T00:00:00+00:00"}},
            ),
        ):
            refresh.tick(NOW, manual=True)
            self.assertEqual(refresh.progress(self.db.health()), (0, 1))
            self.assertEqual(refresh.progress({"willison": {"attempt": "new"}}), (1, 1))

    def test_offer_an_existing_edition_only(self):
        with using("en"), demo.sample(NOW) as (items, conf):
            self.db.ingest(items[1:], NOW)
            with using("es"):
                self.assertIn(
                    "radar --lang en", reader.empty_edition(self.db, conf, NOW, interactive=True)
                )
