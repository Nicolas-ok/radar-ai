from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch

from radar import demo, feeds
from radar.archive import Archive
from radar.settings import Settings
from radar.sync import coverage, due, synchronize
from tests.test_archive import NOW


class Sync(TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.conf = Settings(("mit", "arxiv"))
        self.batch = feeds.Batch(demo.entries(NOW), etag="xx", total=6)

    def run_sync(self, results, now=NOW):
        with patch.object(feeds, "fetch", side_effect=lambda key, *args: results[key]()) as mock:
            synchronize(self.db, self.conf, now)
            return mock

    @staticmethod
    def failure():
        raise feeds.FeedError("HTTP 429", 9000)

    def test_partial(self):
        self.run_sync({"mit": self.failure, "arxiv": lambda: self.batch})
        self.assertEqual(self.db.count_slots(), 0)
        self.assertIn("Cobertura parcial", coverage(self.db, self.conf, NOW))
        self.assertIn("1/2", coverage(self.db, self.conf, NOW))
        self.assertFalse(due(self.db, self.conf, NOW + timedelta(hours=2)))
        self.assertTrue(due(self.db, self.conf, NOW + timedelta(hours=3)))
        self.assertFalse(self.run_sync({}).called)

    def test_no_copy(self):
        self.run_sync({"mit": self.failure, "arxiv": self.failure})
        msg = coverage(self.db, self.conf, NOW)
        self.assertIn("Sin actualización", msg)
        self.assertNotIn("última", msg)
        self.assertFalse(self.db.listing("today", NOW))

    def test_keep_last_good(self):
        self.run_sync({"mit": lambda: self.batch, "arxiv": lambda: self.batch})
        self.assertIn("2/2", coverage(self.db, self.conf, NOW))
        tomorrow = NOW + timedelta(days=1)
        self.run_sync({"mit": self.failure, "arxiv": self.failure}, tomorrow)
        msg = coverage(self.db, self.conf, tomorrow)
        self.assertIn("Sin actualización", msg)
        self.assertIn("última", msg)
        self.assertIn("23:55", msg)
        self.assertEqual(len(self.db.listing("today", tomorrow)), 3)
