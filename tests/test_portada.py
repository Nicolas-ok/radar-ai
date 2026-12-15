import re
import unittest
from dataclasses import replace

from radar.archive import Archive
from radar.castellano import brief
from radar.edition import cover
from radar.reader import detail
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW
from tests.test_plain import decision
from tests.test_ten import eleven


class Portada(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.db.ingest(eleven(), NOW)
        self.ui = Session(self.db, Settings(()), "today", NOW, True, False)
        self.ui.styled = False

    def test_focus(self):
        s = self.ui.frame(125, 41)
        for label in ("Tema", "Prueba", "Hoy · 10", "/ buscar", "Enter leer"):
            self.assertIn(label, s)
        for label in ("En el estudio", "Pliego", "Posible uso", "Por qué importa", "e evidencia"):
            self.assertNotIn(label, s)
        self.ui.styled = True
        s = self.ui.frame(125, 41)
        self.assertIn("48;5;", s)
        self.assertEqual(len(re.sub(r"\x1b\[[0-9;]*m", "", s).splitlines()), 41)
        self.ui.handle("\r")
        self.assertIn("Hoy", self.ui.frame(125, 41))

    def test_reading(self):
        q = "The scheduler reduces latency by up to 27.11%, 61.52%, 49.11%, and 81.03% compared with Alpha, Beta, Gamma, and Delta, respectively."
        d = decision(q)
        c = replace(self.ui.card, decision=d)
        b = brief(d)
        s = cover([c], [b], "today", 0, 1, "", 112, 41, False, "", "", True)
        self.assertIn("81%", s)
        self.assertNotIn("81,03%", s)
        self.assertNotIn("más rápido", s)
        self.assertIn("81,03%", " ".join(detail(c, b, True)))
        self.assertIn("Por qué importa", " ".join(detail(c, b, False)))

    def test_search(self):
        ui = self.ui
        ui.frame(80, 24)
        count = len(ui.cards)
        ui.handle("/")
        for k in "qg+nohay":
            ui.handle(k)
        self.assertFalse(ui.cards)
        ui.handle("ESC")
        self.assertEqual(len(ui.cards), count)
        self.assertFalse(any(c.saved or c.vote or c.read for c in ui.cards))
        ui.handle("/")
        for k in ui.card.decision.primary.title:
            ui.handle(k)
        ui.handle("\r")
        self.assertTrue(ui.cards)
        self.assertFalse(ui.card.read)
        ui.handle("b")
        self.assertEqual(len(ui.cards), count)

    def test_typology(self):
        from radar.edition import _proof

        for phrase, kind in (
            ("We tested in a simulation.", "Simulación"),
            ("We conducted field trials.", "Campo"),
            ("In laboratory experiments, we observed the effect.", "Laboratorio"),
            ("We evaluated real-world datasets.", "Datos"),
            ("We did not conduct field trials.", "—"),
            ("The effect has not been independently replicated.", "—"),
            ("A second publisher reports the same result.", "—"),
        ):
            self.assertEqual(_proof(decision(phrase)), kind)

    def test_precision(self):
        from radar.reader import reading_text

        self.assertIn("34%", reading_text({"summary": "La tasa fue del 34,23%."}))
        self.assertIn("0,19%", reading_text({"summary": "La tasa fue del 0,19%."}))
        close = "Pasó de 58,25% a 57,97%."
        self.assertEqual(reading_text({"summary": close}), close)
        self.assertEqual(
            reading_text({"summary": "El límite fue 99,99%."}), "El límite fue 99,99%."
        )

    def test_status(self):
        from datetime import timedelta

        from radar.archive import stamp
        from radar.sync import edition_status

        sample = dict(ok=True, valid=stamp(NOW), next=stamp(NOW + timedelta(hours=2)))
        self.db.ingest([], NOW, {"mit": sample, "arxiv": dict(sample, warnings=["duplicados"])})
        msg = edition_status(self.db, Settings(("mit", "arxiv")), NOW)
        self.assertIn("2 canales", msg)
        self.assertNotIn("avisos", msg)
        self.assertNotIn("parcial", msg)

    def test_no_false_repetition(self):
        from radar.edition import _proof

        self.assertEqual(
            _proof(decision("The results could not be independently replicated.")), "—"
        )

    def test_editorial_source(self):
        from radar.edition import _headline

        self.assertEqual(
            _headline(
                self.ui.card, {"title": "¿Cuánto demoró?", "summary": "El tiempo bajó un 20%."}
            ),
            "El tiempo bajó un 20%",
        )

    def test_news_columns(self):
        c = self.ui.cards[0]
        info = dict(news=True, title="Una herramienta", summary="Una idea")
        for width in (80, 125):
            view = cover([c], [info], "today", 0, 1, "RADAR", width, 36,
                         False, "", "", True)
            heading = next(line for line in view.splitlines() if "Hoy ·" in line)
            self.assertIn("Fuente", heading)
            self.assertNotIn("Prueba", heading)
