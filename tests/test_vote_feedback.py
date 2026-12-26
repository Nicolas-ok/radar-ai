import unittest
from contextlib import closing
from dataclasses import replace

from radar import demo
from radar.archive import Archive
from radar.explore import explain, vote_feedback
from radar.i18n import using
from radar.terminal import Session
from tests.test_archive import NOW


class VoteFeedback(unittest.TestCase):
    def session(self, lang="es", personalize=True):
        self.enterContext(using(lang))
        items, conf = self.enterContext(demo.sample(NOW))
        db = self.enterContext(closing(Archive(":memory:", personalize=personalize)))
        db.ingest(items, NOW)
        ui = Session(db, conf, "today", NOW, True, True)
        ui.styled = False
        return ui

    def test_demo_vote_and_undo(self):
        ui = self.session()
        ui.idx = next(i for i, c in enumerate(ui.cards) if c.decision.primary.kind != "news")
        self.assertIn("Hasta 10", ui.frame(80, 24))
        keys = [c.key for c in ui.cards]
        for key, effect in (("+", "Más prioridad"), ("-", "Menos prioridad")):
            ui.handle(key)
            frame = ui.frame(80, 24)
            self.assertIn(f"{effect} para Robótica", frame)
            self.assertIn("próxima selección", frame)
            self.assertIn("d deshacer", frame)
            self.assertIn("Robótica · d deshacer", ui.frame(40, 24))
            self.assertIn("próxima selección", ui.frame(80, 24))
            self.assertEqual(keys, [c.key for c in ui.cards])
            self.assertFalse(ui.card.read)
        ui.handle("-")
        self.assertIn("Ya votaste", ui.message)
        ui.handle("d")
        self.assertEqual(ui.card.vote, 1)
        ui.handle("d")
        self.assertFalse(ui.db.preferences().voted)

    def test_english_and_profile(self):
        ui = self.session("en")
        ui.idx = next(i for i, c in enumerate(ui.cards) if c.decision.primary.kind != "news")
        ui.handle("+")
        self.assertIn("Higher priority for Robotics", ui.frame(80, 24))
        ui.handle("\t")
        ui.handle("5")
        screen = ui.frame(80, 24)
        self.assertIn("source", screen)
        self.assertIn("next selection", screen)

    def test_disabled_does_not_claim_affinity(self):
        ui = self.session(personalize=False)
        ui.handle("+")
        self.assertIn("personalización desactivada", ui.message)
        self.assertNotIn("favorece estos temas", " ".join(explain(ui.db, ui.card, "Nota")))
        self.assertFalse(ui.db.preferences().voted)

    def test_vote_scope(self):
        ui = self.session()
        decision = ui.card.decision
        for title, status, expected in (
            ("Robotics and reinforcement learning", "eligible", "2 temas"),
            ("A field study", "eligible", "sin tema reconocido"),
            ("Robotics", "withdrawn", "Nota retirada"),
        ):
            item = replace(decision.primary, title=title, text="")
            card = replace(ui.card, decision=replace(decision, primary=item, status=status))
            self.assertIn(expected, vote_feedback(ui.db, card, "-"))

    def test_first_visit_shortcuts_and_return(self):
        ui = self.session()
        self.assertIn("i por qué", ui.frame(80, 24))
        ui.handle("i")
        self.assertIn("Criterio editorial", ui.frame(80, 24))
        ui.handle("b")
        ui.previous_front = {c.key for c in ui.cards[2:]}
        self.assertIn("2 sin leer que no estaban en portada", ui.frame(80, 24))
        ui.handle("\r")
        ui.handle("b")
        self.assertIn("1 sin leer que no estaba en portada", ui.frame(80, 24))
