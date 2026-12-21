import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from radar import demo, exports, feeds, settings
from radar.archive import Archive
from radar.terminal import Session
from tests.test_archive import NOW


class PortableReader(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(
                os.environ,
                HOME=str(self.root),
                RADAR_HOME="",
                XDG_DATA_HOME=str(self.root / "data"),
                XDG_CONFIG_HOME=str(self.root / "cfg"),
            )
        )

    def cli(self, *args):
        return subprocess.check_output([sys.executable, "-m", "radar", *args], text=True)

    def test_formats_and_offline_text(self):
        for lang in ("es", "en"):
            args = ("--lang", lang, "--offline", "demo")
            payload = json.loads(self.cli(*args, "--format", "json"))
            self.assertTrue(payload["demo"])
            self.assertEqual(payload["language"], lang)
            stories = payload["stories"]
            self.assertEqual(len(stories), 6)
            self.assertEqual([s["url"] for s in stories], self.cli(*args, "--links").splitlines())
            self.assertNotIn("source_text", stories[0])
            full = json.loads(self.cli(*args, "--format", "json", "--include-text"))
            self.assertTrue(full["stories"][0]["source_text"])
            md = self.cli(*args, "--format", "markdown", "--include-text")
            self.assertIn("# RADAR", md)
            self.assertIn(stories[0]["url"], md)
            self.assertNotIn("\x1b", md)
        self.assertFalse((self.root / "data").exists())

    def test_xdg_and_existing_profiles(self):
        data = self.root / "data/radar"
        self.assertEqual(settings.profile(), data)
        self.assertEqual(
            json.loads(self.cli("--offline", "saved", "--format", "json"))["stories"], []
        )
        self.assertTrue((data / "radar.sqlite3").exists())
        config = self.root / "cfg/radar/config.toml"
        config.write_text('[preferences]\nlanguage = "es"\n')
        os.environ.pop("RADAR_LANG", None)
        self.assertIn("Abrir la edición", self.cli("--help"))
        legacy = self.root / ".radar"
        legacy.mkdir()
        self.assertEqual(settings.profile(), legacy)
        os.environ["RADAR_HOME"] = str(self.root / "chosen")
        self.assertEqual(settings.profile(), self.root / "chosen")
        self.assertEqual(settings.config_dir(settings.profile()), settings.profile())

    def test_read_toggle_and_filter(self):
        db = self.enterContext(closing(Archive(":memory:")))
        items, conf = self.enterContext(demo.sample(NOW))
        db.ingest(items, NOW)
        ui = Session(db, conf, "today", NOW, True, True)
        ui.handle("g")
        ui.handle("+")
        key = ui.card.key
        ui.handle("u")
        self.assertTrue(db.get(key).read)
        ui.handle("u")
        card = db.get(key)
        self.assertEqual((card.read, card.saved, card.vote), (False, True, 1))
        ui.handle("f")
        ui.handle("u")
        self.assertNotIn(key, [c.key for c in ui.cards])
        self.assertTrue(db.get(key).read)
        self.assertEqual(db.count_slots(), 0)

    def test_invalid_combinations_do_not_open_profile(self):
        for flags in (
            ("--include-text",),
            ("--links", "--format", "json"),
            ("sync", "--format", "markdown"),
            ("--format", "json", "--ollama"),
        ):
            with self.assertRaises(subprocess.CalledProcessError) as caught:
                subprocess.check_output(
                    [sys.executable, "-m", "radar", *flags], stderr=subprocess.PIPE
                )
            self.assertEqual(caught.exception.returncode, 2)
        self.assertFalse((self.root / "data").exists())

    def test_legacy_data_is_used_in_place(self):
        legacy = self.root / ".radar"
        legacy.mkdir()
        with closing(Archive(legacy / "radar.sqlite3")) as db, demo.sample(NOW) as (items, conf):
            db.ingest(items, NOW)
            key = db.listing("today", NOW)[0].key
            db.action(key, "save")
            db.action(key, "useful")
            before = db.get(key)
            count = db.count_slots()
        out = json.loads(self.cli("saved", "--offline", "--format", "json"))
        self.assertEqual(out["stories"][0]["url"], before.decision.primary.url)
        self.assertFalse((self.root / "data").exists())
        with closing(Archive(legacy / "radar.sqlite3")) as db:
            self.assertEqual(db.get(key), before)
            self.assertEqual(db.count_slots(), count)
            self.assertIsNone(db.last_front(NOW))

    def test_relative_xdg_paths_ignored(self):
        os.environ.update(XDG_CONFIG_HOME="cfg", XDG_DATA_HOME="data")
        self.assertEqual(settings.profile(), self.root / ".radar")
        os.environ["XDG_CONFIG_HOME"] = str(self.root / "cfg")
        self.assertEqual(settings.profile(), self.root / ".local/share/radar")
        self.assertEqual(settings.config_dir(settings.profile()), self.root / "cfg/radar")

    def test_offline_extent_and_withdrawal(self):
        source = feeds.Source(
            "Example",
            "https://example.org",
            1,
            "news",
            re.compile(r"https://example[.]org/story"),
            "en",
        )
        with closing(Archive(":memory:")) as db, demo.sample(NOW) as (items, conf):
            db.ingest(items, NOW)
            card = db.listing("today", NOW)[0]
        for size in (0, 120, 3200):
            node = ET.fromstring(
                f"<item><title>Story</title><link>/story</link>"
                f"<description>{'a' * size}</description></item>"
            )
            item, _ = feeds._entry(source, "example", node)
            current = replace(card, decision=replace(card.decision, primary=item))
            raw = exports.render([current], [None], "saved", False, set(), "json", True)
            row = json.loads(raw)["stories"][0]
            self.assertEqual(row["source_text"], "a" * min(size, 2400) or None)
            self.assertEqual(row["evidence"], "feed_text" if size else "title_only")
        withdrawn = replace(card, decision=replace(card.decision, status="withdrawn"))
        md = exports.render(
            [withdrawn], [{"summary": "stale"}], "saved", False, set(), "markdown", True
        )
        self.assertNotIn("stale", md)
        self.assertIn("retiró", md)
