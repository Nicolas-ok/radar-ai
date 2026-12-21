import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
import webbrowser
from contextlib import closing, redirect_stdout
from dataclasses import replace
from unittest.mock import patch

from radar import demo, reader
from radar.archive import Archive
from radar.terminal import Session
from tests.test_archive import NOW


class Linear(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, RADAR_HOME=self.home))
        items, self.conf = self.enterContext(demo.sample(NOW))
        self.db = self.enterContext(closing(Archive(":memory:")))
        self.db.ingest(items, NOW)
        self.ui = Session(self.db, self.conf, "today", NOW, True, True)
        self.ui.styled = False

    def run_cli(self, *args):
        return subprocess.check_output(
            [sys.executable, "-m", "radar", "--lang", "en", *args], text=True
        )

    def test_export(self):
        urls = self.run_cli("demo", "--links").splitlines()
        self.assertEqual(len(urls), 6)
        self.assertTrue(all(url.startswith("https://") for url in urls))
        linear = self.run_cli("--plain", "demo", "--links")
        self.assertEqual(
            [line.strip() for line in linear.splitlines() if line.strip().startswith("https://")],
            urls,
        )
        self.assertNotIn("\x1b", linear)
        self.assertEqual(self.run_cli("--offline", "saved", "--links"), "")

    def test_scope(self):
        self.ui.handle("e")
        self.assertIn("Texto del canal", self.ui.frame(80, 24))
        self.assertFalse(self.ui.card.read)
        card = self.ui.card
        item = replace(card.decision.primary, text="", url="")
        title_only = replace(card, decision=replace(card.decision, primary=item))
        lines = reader.detail(title_only, evidence=True)
        self.assertIn("Solo título", " ".join(lines))
        self.assertIn("Enlace no disponible", lines)

    def test_browser_failure_preserves_position(self):
        ui = self.ui
        ui.demo = ui.offline = False
        for failure in (False, OSError(), webbrowser.Error()):
            with patch("radar.terminal.webbrowser.open", side_effect=[failure]):
                ui.handle("o")
            self.assertEqual(ui.view, "evidence")
            self.assertIn(ui.card.decision.primary.url, ui.frame(80, 24))
            self.assertFalse(ui.card.read)
            ui.handle("b")
            self.assertEqual(ui.view, "list")

    def test_theme_uses_terminal_pair(self):
        self.ui.styled = True
        screen = self.ui.frame(80, 24)
        self.assertNotIn("38;5;", screen)
        self.assertIn("\x1b[1;7m", screen)
        self.ui.styled = False
        self.assertNotIn("\x1b", self.ui.frame(80, 24))

    def test_saved_export_preserves_state(self):
        card = self.ui.card
        self.db.action(card.key, "save")
        self.db.action(card.key, "useful")
        before = self.db.get(card.key)
        slots = self.db.count_slots()
        for mode in ("saved", "today"):
            for links in ("only", "inline"):
                with redirect_stdout(io.StringIO()) as output:
                    reader.show(self.db, self.conf, mode, NOW, False, True, False, links=links)
                if mode == "saved":
                    self.assertIn(card.decision.primary.url, output.getvalue())
                self.assertEqual(self.db.get(card.key), before)
                self.assertEqual(self.db.count_slots(), slots)
                self.assertIsNone(self.db.last_front(NOW))

    def test_urls_preserve_query_and_reject_controls(self):
        card = self.ui.card
        decision = card.decision
        valid = "https://example.org/article?id=1&id=2#notes"
        for url in (valid, "", "file:///tmp/x", "https://example.org/x\nmore", "https://u@host"):
            item = replace(decision.primary, url=url)
            current = replace(card, decision=replace(decision, primary=item))
            self.assertEqual(reader.original_url(current), valid if url == valid else "")

    def test_offline_and_nested_evidence(self):
        ui = self.ui
        ui.demo = False
        ui.handle("j")
        key = ui.card.key
        with patch("radar.terminal.webbrowser.open") as browser:
            ui.handle("o")
            ui.handle("o")
            browser.assert_not_called()
        self.assertEqual(ui.view, "evidence")
        ui.handle("b")
        self.assertEqual((ui.view, ui.card.key, ui.card.read), ("list", key, False))

    def test_light_dark_and_unstyled_keep_state_markers(self):
        ui = self.ui
        for key in ("g", "j", "\r", "b", "j", "+"):
            ui.handle(key)
        for width in (40, 80, 120):
            ui.styled = False
            plain = ui.frame(width, 24)
            self.assertIn("*", plain)
            self.assertIn("›", plain)
            ui.styled = True
            styled = ui.frame(width, 24)
            self.assertEqual(re.sub(r"\x1b\[[0-9;]*m", "", styled), plain)
            # Only the terminal's cyan accent is added to the default theme.
            for seq in re.findall(r"\x1b\[([0-9;]+)m", styled):
                self.assertLessEqual(set(seq.split(";")), {"0", "1", "2", "7", "36", "39"})
