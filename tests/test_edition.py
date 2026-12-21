import re
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from radar.archive import Archive
from radar.live import Options
from radar.settings import Settings
from radar.terminal import Session
from tests.test_preferences import NOW, article
from tests.test_ten import eleven


class Edition(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.db = Archive(self.home / "profile.db")
        self.addCleanup(self.db.close)

    def session(self, offline=True):
        return Session(self.db, Settings(("mit",)), "today", NOW, offline, False)

    def test_help_shows_marks_without_scrolling(self):
        self.db.ingest(eleven(), NOW)
        ui = self.session()
        ui.styled = False
        for width, height in [(42, 16), (80, 24), (125, 41)]:
            before = ui.frame(width, height)
            ui.handle("?")
            help_text = ui.frame(width, height)
            self.assertIn("Símbolos de portada", help_text)
            for mark, label in zip(
                "›+−*·",
                ("Seleccionada", "Votaste útil", "Votaste irrelevante", "Guardada", "Leída"),
                strict=True,
            ):
                self.assertRegex(help_text, re.escape(mark) + r" +" + label)
            ui.handle("?")
            self.assertEqual(before, ui.frame(width, height))

    def test_shared_navigation(self):
        from radar.i18n import using

        self.db.ingest(eleven(), NOW)
        for lang in ("es", "en"):
            with using(lang):
                ui = self.session()
                for key in ("", "\r", "e", "b", "i", "b", "b", "?", "b", "s", "b", "m", "b", "\t", "5"):
                    if key:
                        ui.handle(key)
                    for width, height in ((42, 16), (80, 24), (138, 30)):
                        with self.subTest(lang=lang, view=ui.view, width=width):
                            ui.styled = True
                            screen = ui.frame(width, height)
                            ui.styled = False
                            plain = ui.frame(width, height)
                            self.assertEqual(re.sub(r"\x1b\[[0-9;]*m", "", screen), plain)
                            self.assertEqual(len(plain.splitlines()), height)
                            self.assertLess(max(map(len, plain.splitlines())), width)
                            if width >= 80:
                                self.assertIn("\x1b[1;36mRADAR", screen)
                            self.assertIn("\x1b[36m", screen.splitlines()[-1])
                            if ui.view != "list" or ui.mode == "profile":
                                header = next(line for line in screen.splitlines() if line)
                                self.assertIn("\x1b[1;36m", header.removeprefix("\x1b[1;36mRADAR"))

    def test_every_section(self):
        self.db.ingest(eleven(), NOW)
        ui = self.session()
        ui.styled = False
        for key, label in [
            ("?", "Ayuda"),
            ("b", "Hoy"),
            ("i", "Criterio editorial"),
            ("e", "Evidencia"),
            ("b", "Criterio editorial"),
            ("b", "Hoy"),
            ("\r", "Lectura"),
            ("\t", "Índice"),
            ("5", "Mis preferencias"),
            ("\t", "Índice"),
            ("3", "Guardados"),
        ]:
            ui.handle(key)
            for width, height in [(42, 16), (80, 24), (125, 41)]:
                screen = ui.frame(width, height)
                self.assertIn(label, screen)
                self.assertEqual(len(screen.splitlines()), height)
                self.assertLess(max(map(len, screen.splitlines())), width)
                self.assertNotIn("\x1b", screen)
                if width == 125:
                    self.assertIn("RADAR", screen)

    def test_browse_without_reading(self):
        self.db.ingest(eleven(), NOW)
        ui = self.session()
        for w, h in [(80, 24), (42, 16), (120, 30)]:
            for _ in range(10):
                plain = re.sub(r"\033\[[0-9;]+m", "", ui.frame(w, h))
                self.assertLessEqual(len(plain.splitlines()), h)
                self.assertLess(max(map(len, plain.splitlines())), w)
                ui.handle("j")
            ui.idx = 0
        self.assertFalse(any(c.read for c in self.db.listing("today", NOW)))
        ui.handle("j")
        key = ui.card.key
        ui.handle("+")
        ui.switch("week")
        ui.handle("d")
        self.assertEqual(self.db.get(key).vote, 0)
        ui.switch("today")
        self.assertEqual(ui.card.key, key)

    def test_preferences_persist_and_offline(self):
        ui = self.session()
        ui.switch("profile")
        for k in "arc":
            ui.handle(k)
        self.assertEqual(Options.load(self.home), Options(auto=False, alerts=True, context=False))
        with patch("radar.cli._background") as launch:
            self.session().refresh.tick(NOW, True)
            self.session(False).refresh.tick(NOW)
            launch.assert_not_called()

    def test_background_once(self):
        ui = self.session(False)
        with patch("radar.cli._background") as launch:
            launch.return_value.poll.return_value = None
            ui.refresh.tick(NOW)
            ui.refresh.tick(NOW, True)
            launch.assert_called_once()
            launch.return_value.poll.return_value = 0
            self.assertTrue(ui.refresh.tick(NOW)[0])
            self.assertFalse(ui.refresh.tick(NOW)[0])

    def test_external_changes_and_alert(self):
        self.db.ingest([article(1, "Robot perception")], NOW)
        Options(auto=False, alerts=True).save(self.home)
        ui = self.session(False)
        ui.handle("+")
        key = ui.card.key
        later = article(2, "Robot navigation")
        later = replace(
            later,
            text=later.text + " We publish the method, evaluation protocol and per-site results.",
        )
        with (
            closing(Archive(self.db.path)) as writer,
            patch("radar.live.notify") as alert,
            patch("radar.terminal.datetime") as clock,
        ):
            clock.now.return_value = NOW
            writer.ingest([later], NOW)
            self.assertTrue(ui.tick())
            self.assertEqual(ui.card.key, key)
            self.assertEqual(len(ui.cards), 2)
            writer.action(key, "save")
            ui.tick()
            self.assertTrue(ui.card.saved)
            alert.assert_called_once()

    def test_full_spread(self):
        self.db.ingest(eleven(), NOW)
        ui = self.session()
        self.assertIn("10  ", re.sub(r"\033\[[0-9;]+m", "", ui.frame(80, 24)))
        ui.handle("0")
        self.assertTrue(self.db.get(ui.cards[9].key).read)
        ui.handle("b")
        ui.handle("i")
        self.assertIn("Criterio editorial", ui.frame(80, 24))
        ui.handle("b")
        ui.handle("f")
        self.assertIn("Sin leer", ui.frame(80, 24))
        self.assertTrue(all(not c.read for c in ui.cards))

    def test_recap_separate_from_today(self):
        from datetime import timedelta

        self.db.ingest(eleven(), NOW)
        self.session()
        ui = Session(self.db, Settings(()), "today", NOW + timedelta(minutes=10), True, False)
        self.assertIn("De la semana", ui.frame(80, 24))
        self.assertEqual(len(set(c.key for c in ui.cards)), 10)
        self.assertEqual(len(self.db.listing("today", NOW + timedelta(minutes=10))), 1)
        self.assertEqual(self.db.count_slots(), 11)

    def test_extra_feed(self):
        from radar.feeds import _parse
        from tests.test_feeds import preprint, rss

        a = _parse("arxiv_apps", rss(preprint("v1", "cross"))).items[0]
        self.assertIsNone(a.published_at)
        self.assertEqual(a.work_id, "arxiv:2605.12223")

    def test_cross_listing_is_not_a_correction(self):
        item = article(1, "Robot perception")
        self.db.ingest([item], NOW)
        self.db.ingest([replace(item, id="another", feed="arxiv_apps", published_at=None)], NOW)
        self.assertFalse(self.db.listing("today", NOW)[0].changed)

    def test_pliego_keeps_index_and_reading_position(self):
        self.db.ingest(eleven(), NOW)
        ui = self.session()
        ui.styled = False

        def index_rows():
            return [
                n
                for n, line in enumerate(ui.frame(80, 24).splitlines())
                if re.match(r"^[ ›]\d\d ", line)
            ]

        initial = index_rows()
        self.assertEqual(len(initial), 10)
        self.assertIn("Tema", ui.frame(80, 24))
        self.assertIn("Prueba", ui.frame(80, 24))
        for _ in range(9):
            ui.handle("j")
            self.assertEqual(initial, index_rows())
        ui.handle("e")
        self.assertEqual(ui.view, "evidence")
        self.assertFalse(self.db.get(ui.card.key).read)
        ui.frame(42, 16)
        ui.handle("j")
        before = ui.frame(42, 16)
        ui.handle("?")
        ui.frame(42, 16)
        ui.handle("b")
        self.assertEqual(before, ui.frame(42, 16))
        ui.handle("e")
        self.assertEqual(ui.view, "list")
        self.assertIn("Enter", ui.frame(42, 16))
        ui.handle("\r")
        self.assertTrue(self.db.get(ui.card.key).read)
        ui.handle("\r")
        self.assertEqual(ui.view, "list")

    def test_fact_from_evidence(self):
        from radar.castellano import brief

        self.db.ingest(eleven(), NOW)
        d = self.db.listing("today", NOW)[0].decision
        text = "Our detector achieves an average AUC of 81.2% in the experiment."

        def render(sentence):
            return brief(
                replace(
                    d,
                    primary=replace(
                        d.primary, title="Detecting AI-generated videos", text=sentence
                    ),
                    passage=sentence,
                )
            )

        self.assertIn("81,2%", render(text)["measure"])
        self.assertNotIn("81,2%", render(text)["fact"])
        self.assertFalse(render("We could not show that " + text).get("fact"))

    def test_decimal_does_not_end_evidence(self):
        from radar.castellano import brief

        self.db.ingest(eleven(), NOW)
        d = self.db.listing("today", NOW)[0].decision
        baseline = "Given the same measurements, fate accuracy was 67.1% (baseline, 65.7%)."
        result = "Adding a segmented image raised fate accuracy to 71.4%."
        p = replace(
            d.primary, title="Predicting cellular development", text=baseline + " " + result
        )
        info = brief(replace(d, primary=p, passage=result))
        self.assertIn(baseline, info["evidence"])
        self.assertIn("67,1%", info["summary"])

    def test_reader_hides_internal_keys(self):
        from radar.reader import front

        self.db.ingest(eleven(), NOW)
        ui = self.session()
        key = ui.card.key
        self.assertNotIn(key, front([ui.card], [None], "RADAR"))
        for view in ("detail", "evidence"):
            ui.view = view
            screen = ui.frame(100, 200)
            self.assertNotIn("Ficha ·", screen)
            self.assertNotIn(key, screen)
        self.assertIn(ui.card.decision.primary.url, screen)


class ContextPreview(unittest.TestCase):
    def test_space_and_limits(self):
        from radar.edition import cover

        with closing(Archive(":memory:")) as db:
            db.ingest([article(1, "Robot navigation")], NOW)
            group = db.listing("today", NOW)
            info = dict(
                title="Prueba",
                summary="Resultado.",
                context="Importancia.",
                use="Aplicación.",
                limit="Límite.",
            )

            def frame(context):
                return cover(group, [info], "today", 0, 1, "", 90, 25, False, "", "", context)

            self.assertNotIn("Importancia.", frame(True))
            self.assertNotIn("Aplicación.", frame(True))
            self.assertNotIn("Importancia.", frame(False))
            self.assertIn("Límite.", frame(False))

    def test_large_page(self):
        from radar.edition import cover

        with closing(Archive(":memory:")) as db:
            db.ingest(eleven(), NOW)
            cards = db.listing("today", NOW)[:10]
            cards[1] = replace(cards[1], vote=1)
            info = dict(
                title="Prueba", summary="Resultado.", context="Motivo.", use="Uso.", limit="Límite."
            )
            for focus in (0, 9):
                screen = cover(
                    cards,
                    [info] * 10,
                    "today",
                    focus,
                    10,
                    "",
                    124,
                    41,
                    False,
                    "",
                    "",
                    True,
                    {c.key for c in cards[1:]},
                )
                self.assertEqual(len(screen.splitlines()), 41)
                self.assertIn("02  +", screen)
                for label in ("Por qué importa", "Posible uso"):
                    self.assertNotIn(label, screen)
                for label in ("Hallazgo", "Fuente", "Límite", "De la semana · 9"):
                    self.assertIn(label, screen)

    def test_reading_anchor(self):
        from radar.edition import cover

        with closing(Archive(":memory:")) as db:
            db.ingest(eleven(), NOW)
            cards = db.listing("today", NOW)[:10]
            briefs = [
                dict(short="Breve", title=f"Un titular número {i}", summary="Un resultado.")
                for i in range(10)
            ]
            for width, rows in [(88, 34), (112, 41)]:
                for focus in (0, 9):
                    screen = cover(
                        cards, briefs, "today", focus, 10, "", width, rows, False, "", "", True
                    )
                    self.assertIn(f"{focus + 1:02} / 10", screen)
                    self.assertEqual(screen.count(briefs[focus]["title"]), 1)
                    self.assertIn(cards[focus].decision.primary.title[:14], screen)
                    self.assertNotIn("\x1b", screen)
                    self.assertIn("q salir", screen)
                    self.assertLessEqual(max(map(len, screen.splitlines())), width)
