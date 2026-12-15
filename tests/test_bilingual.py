import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from radar import demo
from radar.archive import Archive
from radar.edition import cells
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW


class Bilingual(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(
                os.environ,
                RADAR_HOME=folder,
                LC_ALL="",
                LC_MESSAGES="",
                LANG="es_AR.UTF-8",
                RADAR_LANG="",
            )

            def run(*args):
                return subprocess.check_output(
                    [sys.executable, "-m", "radar", *args], env=env, text=True
                )

            self.assertIn("datos ficticios", run("demo"))
            env["LC_MESSAGES"] = "en_GB"
            self.assertIn("fictional", run("demo"))
            self.assertIn("datos ficticios", run("demo", "--lang", "es"))
            self.assertFalse(list(Path(folder).iterdir()))
            Path(folder, "config.toml").write_text('[preferences]\nlanguage="es"')
            self.assertIn("datos ficticios", run("demo"))
            self.assertIn("fictional", run("--lang", "en", "demo"))
            self.assertIn("Guardados", run("saved", "--offline"))
            env["RADAR_LANG"] = "en"
            self.assertIn("Saved", run("saved", "--offline"))
            env["RADAR_LANG"] = "en"
            self.assertIn("fictional", run("demo"))
            self.assertIn("datos ficticios", run("demo", "--lang", "es"))
            env["LC_ALL"] = "es_MX.UTF-8"
            self.assertIn("datos ficticios", run("demo", "--lang", "auto"))

    def test_same_profile(self):
        from radar.i18n import using

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(demo.entries(NOW), NOW)
        with using("es"):
            ui = Session(db, Settings(()), "today", NOW, True, True)
            keys = [c.key for c in ui.cards]
            ui.handle("+")
            ui.handle("g")
            originals = [ui.summary(c)["evidence"] for c in ui.cards]
        with using("en"):
            ui = Session(db, Settings(()), "today", NOW, True, True)
            self.assertEqual([c.key for c in ui.cards], keys)
            self.assertEqual([ui.summary(c)["evidence"] for c in ui.cards], originals)
            self.assertTrue(ui.card.saved and ui.card.vote)
            for w, h in [(42, 19), (80, 24), (125, 41)]:
                for key in (
                    "?",
                    "b",
                    "s",
                    "b",
                    "i",
                    "b",
                    "\r",
                    "e",
                    "b",
                    "b",
                    "\t",
                    "5",
                    "\t",
                    "1",
                ):
                    ui.handle(key)
                    frame = ui.frame(w, h)
                    self.assertLessEqual(len(frame.splitlines()), h)
                    self.assertLessEqual(
                        max(
                            cells(re.sub(r"\x1b\[[0-9;]*m", "", line))
                            for line in frame.splitlines()
                        ),
                        w,
                    )
            ui.handle("j")
            ui.handle("\r")
            self.assertIn("Why it matters", ui.frame(100, 36))

    def test_draft_language(self):
        from radar.i18n import using
        from radar.inference import DRAFT, REVIEW, identity
        from radar.language import _consistent

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(demo.entries(NOW), NOW)
        conf = Settings(())
        d = Session(db, conf, "today", NOW, True, True).card.decision
        draft, content = identity(d, conf, DRAFT)
        review = identity(d, conf, REVIEW)
        with using("en"):
            localized, source = identity(d, conf, DRAFT)
            self.assertNotEqual(draft, localized)
            self.assertEqual(source, content)
            self.assertEqual(review, identity(d, conf, REVIEW))
            quote = "The cost fell by 12.5%."
            self.assertTrue(_consistent(quote, quote))
            self.assertFalse(_consistent("The cost rose by 12.5%.", quote))
            self.assertFalse(_consistent("El costo bajó un 12,5%.", quote))
            self.assertFalse(_consistent("The cost fell by 25%.", quote))

    def test_success_rate_preserves_repeat(self):
        from radar.castellano import _metric
        from radar.i18n import using

        with using("en"):
            result = _metric("Success went from 21.3% to 76.2% and to 72% in a repeat test.")
            self.assertEqual(
                result, "Success rate went from 21.3% to 76.2% and reached 72% in a repeat test."
            )

    def test_english_catalog_covers_shared_extractor(self):
        from radar import english, meaning, plain
        from radar.i18n import label, using

        with using("en"):
            for key, value in plain.MEASURES.items():
                self.assertNotEqual(english.measurement(key, value).question, value.question)
            for key, value in meaning.TASKS.items():
                self.assertNotEqual(english.local_task(key, value).action, value.action)
            for value in plain.TASKS.values():
                self.assertNotEqual(label(value), value)
