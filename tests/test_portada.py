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

    def test_mixed_cover_at_laptop_height(self):
        from radar.i18n import using

        cards = list(self.ui.cards[:10])
        d = cards[0].decision
        source = "Archivo · Andrea González"
        cards[0] = replace(cards[0], decision=replace(d, primary=replace(d.primary, source=source)))
        briefs = [self.ui.summary(c) for c in cards]
        briefs[-1] = dict(briefs[-1], news=True)
        for language, caption in (("es", "Hallazgo"), ("en", "Finding")):
            with using(language):
                for styled in (True, False):
                    frame = cover(
                        cards, briefs, "today", 0, 10, "12:30", 138, 30, styled, "", "", True,
                        recap={c.key for c in cards[2:]}, preferences=self.db.preferences(),
                    )
                    lines = re.sub(r"\x1b\[[0-9;]*m", "", frame).splitlines()
                    self.assertEqual(len(lines), 30)
                    self.assertIn(caption, frame)
                    self.assertIn(source, frame)
                    self.assertTrue(next(line for line in lines if "›01" in line).rstrip().endswith("Archivo"))
                    self.assertTrue(any(line.strip().startswith("10 ") for line in lines))
                    self.assertIn("Enter", lines[-1])
                    self.assertEqual("\x1b" in frame, styled)
                    if styled:
                        headers = "Tema +Fuente" if language == "es" else "Topic +Source"
                        self.assertRegex(frame, r"\x1b\[39m +" + headers)
                        second = next(row for row in frame.splitlines() if " 02" in row)
                        self.assertRegex(second, r"\x1b\[39m +[^\x1b]+\x1b\[0m$")
                        self.assertNotIn("\x1b[2m", second)

    def test_cover_hierarchy(self):
        self.ui.styled = True
        frame = self.ui.frame(138, 30)
        self.assertIn("\x1b[1;36mRADAR\x1b[0m", frame)
        self.assertIn("\x1b[1;36mHoy ·", frame)
        self.assertRegex(frame, r"\x1b\[2m +Tema +Prueba")
        self.assertIn("\x1b[1;7m›01", frame)
        self.assertIn("\x1b[36mEnter\x1b[0m leer", frame.splitlines()[-1])
        self.ui.styled = False
        self.assertEqual(re.sub(r"\x1b\[[0-9;]*m", "", frame), self.ui.frame(138, 30))

    def test_focus(self):
        s = self.ui.frame(125, 41)
        for label in ("Tema", "Prueba", "Hoy · 10", "/ buscar", "Enter leer"):
            self.assertIn(label, s)
        self.assertEqual(s.count("Por qué importa"), 1)
        self.assertIn(self.ui.summary(self.ui.card)["context"], " ".join(s.split()))
        for label in ("En el estudio", "Pliego", "Posible uso", "e evidencia"):
            self.assertNotIn(label, s)
        self.ui.styled = True
        s = self.ui.frame(125, 41)
        self.assertIn("\x1b[1;7m", s)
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

    def test_conditions_only_if_complete_and_distinct(self):
        quote = "We measured throughput at Q4 with 16 GB VRAM."
        result = "Latency fell by 20%."
        d = decision(result)
        item = replace(d.primary, text=result + " " + quote)
        card = replace(self.ui.card, decision=replace(d, primary=item))

        def show(width, rows, summary=result):
            info = dict(title="Latency", news=True, summary=summary, limit="One device only.")
            frame = cover([card], [info], "today", 0, 1, "", width, rows, False, "", "", True)
            return " ".join(frame.split())

        for width, rows in ((80, 24), (138, 30)):
            frame = show(width, rows)
            self.assertIn("Condiciones", frame)
            self.assertIn(quote, frame)
            self.assertIn("One device only.", frame)
            self.assertEqual(show(width, rows, result + " " + quote).count(quote), 1)
        self.assertNotIn("Condiciones", show(40, 10))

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
