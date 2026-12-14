import os
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from radar import demo, feeds, indexes, live, sync
from radar.archive import Archive
from radar.castellano import brief
from radar.settings import Settings
from tests.test_archive import NOW


class Launch(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)

    def test_demo_evidence(self):
        self.db.ingest(demo.entries(NOW), NOW)
        cards = self.db.listing("today", NOW, pin=True)
        self.assertEqual(len(cards), 3)
        for card in cards:
            story = brief(card.decision)
            self.assertTrue(story, card.decision.primary.title)
            for field in ("context", "use", "limit", "summary", "evidence"):
                self.assertTrue(story.get(field), field)
            for quote in story["evidence"]:
                self.assertTrue(
                    quote == card.decision.primary.title or quote in card.decision.primary.text
                )

    def test_quota(self):
        conf = Settings(("materials", "robotics", "mit"))
        with patch.object(
            feeds,
            "fetch",
            side_effect=[feeds.FeedError("HTTP 429", 3600), feeds.FeedError("HTTP 429", 3600)],
        ) as fetch:
            sync.synchronize(self.db, conf, NOW)
        self.assertEqual({c.args[0] for c in fetch.call_args_list}, {"materials", "mit"})
        health = self.db.health()
        self.assertEqual(health["materials"]["next"], health["robotics"]["next"])
        self.assertIn("OpenAlex", health["robotics"]["error"])

        with patch.object(feeds, "fetch") as fetch:
            sync.synchronize(self.db, Settings(("efficiency",)), NOW)
            fetch.assert_not_called()
        self.assertEqual(self.db.health()["efficiency"]["next"], health["materials"]["next"])

    def test_key(self):
        with (
            patch.dict(os.environ, OPENALEX_API_KEY="test+a"),
            patch.object(
                indexes, "_get", return_value=(200, {}, b'{"results":[],"meta":{"count":0}}')
            ) as get,
            patch.object(indexes.time, "sleep"),
        ):
            indexes.fetch("materials", time.monotonic() + 15)
            url = urlsplit(get.call_args.args[0])
            self.assertEqual(url.hostname, "api.openalex.org")
            self.assertNotIn("test+a", url.query)
            self.assertEqual(get.call_args.args[1], {"Authorization": "Bearer test+a"})
            indexes.download("https://api.crossref.org/works/", time.monotonic() + 15)
            self.assertEqual(get.call_args.args[1], {})

    def test_linux(self):
        with (
            patch.object(live.sys, "platform", "linux"),
            patch.object(live.subprocess, "run") as run,
        ):
            live.notify()
            self.assertEqual(run.call_args.args[0][0], "notify-send")

    def test_secret_not_in_health(self):
        with (
            patch.dict(os.environ, OPENALEX_API_KEY="fake-key"),
            patch.object(indexes, "download", side_effect=ValueError("url?api_key=fake-key")),
            patch.object(indexes.time, "sleep"),
        ):
            sync.synchronize(self.db, Settings(("materials",)), NOW)
        self.assertNotIn("fake-key", str(self.db.health()))
        self.assertFalse(self.db.health()["materials"]["ok"])

    def test_linux_fallback(self):
        with (
            patch.object(live.sys, "platform", "linux"),
            patch.object(live.subprocess, "run", side_effect=FileNotFoundError),
            patch("builtins.print") as output,
        ):
            live.notify()
            output.assert_called_once_with("\a", end="", flush=True)
