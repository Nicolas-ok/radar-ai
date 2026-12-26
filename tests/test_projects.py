import unittest
from datetime import UTC, datetime

from radar.archive import Archive
from radar.demo import sample
from radar.projects import advice, report, watch


class Projects(unittest.TestCase):
    def test_local(self):
        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)
        with sample(now) as (items, _):
            db.ingest(items, now)
            watch(db, "specialist models")
            watch(db, "Specialist Models")
            self.assertIn(items[0].title, report(db, now))
            watch(db, "specialist models", remove=True)
            watch(db, "model")
            self.assertNotIn(items[0].title, report(db, now))

    def test_signals(self):
        self.assertTrue(advice("Delta adds support for offline builds"))
        self.assertTrue(advice("Delta elimina el soporte para Python"))
        self.assertFalse(advice("Delta plans to add support for offline builds"))
        self.assertFalse(advice("Delta no incorpora soporte para video"))
        self.assertFalse(advice("Delta adds support for video?"))

    def test_home(self):
        from radar.terminal import Session

        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)
        with sample(now) as (items, conf):
            db.ingest(items, now)
            ui = Session(db, conf, "today", now, True, True)
            ui.styled = False
            name = ui.card.decision.primary.title.split()[1]
            for key in "m+" + name + "\r":
                ui.handle(key)
            self.assertIn(name, ui.frame(120, 40))
            ui.handle("b")
            home = ui.frame(120, 40)
            self.assertIn("◆", home)
            self.assertIn("Por qué te interesa", home)
            self.assertIn("Seguís", home)
            self.assertIn("m proyectos", ui.frame(80, 24))
            for key in "m-" + name + "\rb":
                ui.handle(key)
            self.assertNotIn("◆", ui.frame(120, 40))

    def test_change_and_votes(self):
        from dataclasses import replace

        from radar.edition import _insights
        from radar.i18n import using
        from radar.preferences import Preferences

        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)
        with sample(now) as (items, _), using("en"):
            db.ingest(items, now)
            card = db.listing("today", now)[0]
            item = replace(card.decision.primary, title="Robotics kit now supports depth sensors")
            card = replace(card, decision=replace(card.decision, primary=item))
            fields = dict(_insights(card, [], Preferences([("other", 1, item)])))
            self.assertEqual(fields["What changed"], item.title)
            self.assertIn("Robotics", fields["Your interests"])
            self.assertIn("Repeat", fields["What to try"])
            own = Preferences([(card.key, 1, item)])
            self.assertNotIn("Your interests", dict(_insights(card, [], own)))

    def test_one_key_follow(self):
        from dataclasses import replace

        from radar.projects import candidates
        from radar.terminal import Session

        self.assertEqual(candidates("Show HN: Copper Bay — a local editor")[0], "Copper Bay")
        self.assertEqual(candidates("parcel-kit 0.1a0")[0], "parcel-kit")
        self.assertEqual(candidates("Copper Bay agrega soporte para audio")[0], "Copper Bay")
        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)
        with sample(now) as (items, conf):
            items[0] = replace(items[0], title="Copper Bay — " + items[0].title)
            db.ingest(items, now)
            ui = Session(db, conf, "today", now, True, True)
            ui.styled = False
            ui.idx = next(i for i, c in enumerate(ui.cards) if c.decision.primary.title.startswith("Copper Bay"))
            ui.handle("\r")
            self.assertIn("[t]  Seguir Copper Bay", ui.frame(100, 32))
            ui.styled = True
            self.assertIn("\x1b[36m[t]", ui.frame(100, 32))
            ui.styled = False
            ui.handle("t")
            ui.styled = True
            frame = ui.frame(100, 32)
            self.assertNotIn("1;7m", frame)
            self.assertIn("← →\x1b[0m otras sugerencias", frame)
            self.assertIn("\x1b[39m", frame)
            ui.styled = False
            self.assertIn("Copper Bay", report(db, now))
            self.assertIn("[t]  Dejar de seguir Copper Bay", ui.frame(100, 32))
            ui.handle("b")
            self.assertIn("◇", ui.frame(100, 32))
            ui.handle("\r")
            ui.handle("RIGHT")
            self.assertIn("[t]  Seguir Copper ", ui.frame(100, 32))
            ui.handle("LEFT")
            ui.handle("t")
            self.assertNotIn("Copper Bay", report(db, now))
