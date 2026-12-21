import unittest
from dataclasses import replace
from datetime import timedelta

from radar.archive import Archive, local_day
from radar.i18n import using
from radar.projects import candidates
from radar.reader import detail
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW
from tests.test_ten import eleven


class Morning(unittest.TestCase):
    def setUp(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(eleven(), NOW)
        self.ui = Session(db, Settings(()), "today", NOW, True, False)

    def test_return(self):
        ui = self.ui
        keys = [c.key for c in ui.cards]
        for k in "\rbg-\t5b":
            ui.handle(k)
        self.assertEqual(keys, [c.key for c in ui.cards])
        self.assertTrue(ui.card.read and ui.card.saved)
        self.assertEqual(ui.card.vote, -1)
        ui.switch("saved")
        ui.handle("g")
        ui.switch("today")
        self.assertFalse(ui.card.saved)
        ui.now += timedelta(days=1)
        ui.switch("today")
        self.assertEqual(ui.edition_day, local_day(ui.now))

    def test_search(self):
        ui = self.ui
        target = ui.cards[-1]
        for k in "/" + target.decision.primary.title + "\r":
            ui.handle(k)
        ui.idx = next(i for i, c in enumerate(ui.cards) if c.key == target.key)
        for k in "\rbb":
            ui.handle(k)
        self.assertEqual(ui.card.key, target.key)

    def test_find_saved_and_read_stories_after_they_leave_today(self):
        db = self.ui.db
        saved, read, both = self.ui.cards[:3]
        for c in (saved, both):
            db.action(c.key, "save")
        for c in (read, both):
            db.action(c.key, "read")
        ui = Session(db, Settings(()), "today", NOW + timedelta(days=20), True, False)
        self.assertFalse(ui.cards)
        ui.styled = False
        for k in "/a\r":
            ui.handle(k)
        self.assertCountEqual([c.key for c in ui.cards], [saved.key, read.key, both.key])
        self.assertIn("Historial", ui.frame(80, 24))
        self.assertFalse(db.get(saved.key).read)
        ui.handle("b")
        self.assertFalse(ui.cards)
        ui.switch("saved")
        for k in "/a\r":
            ui.handle(k)
        self.assertCountEqual([c.key for c in ui.cards], [saved.key, both.key])

    def test_news(self):
        c = self.ui.card
        title = "Cedar now supports tablets"
        body = "The editor now runs on tablets."
        for tail in ("", " It also works offline."):
            d = replace(
                c.decision,
                primary=replace(c.decision.primary, kind="news", title=title, text=body + tail),
                reasons=(),
            )
            card = replace(c, decision=d)
            s = dict(news=True, title=title, summary=body, evidence=[title, body])
            with using("en"):
                self.assertNotIn("abstract", " ".join(detail(card, s)))
                proof = " ".join(detail(card, s, True))
                self.assertEqual(proof.count(title), 1)
                self.assertEqual(proof.count(body), 1)
                self.assertIn(body + tail, proof)

    def test_project_subject(self):
        self.assertEqual(candidates("Cedar now lets teams deploy on Alpine")[0], "Cedar")
        self.assertEqual(candidates("Introducing Cedar for Alpine")[0], "Cedar")

    def test_keep_news_warning(self):
        c = self.ui.card
        s = dict(news=True, title="New editor", summary="A release.", limit="Community submission.")
        self.assertEqual(detail(c, s).count(s["limit"]), 1)
