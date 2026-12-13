import unittest
from datetime import timedelta
from unittest.mock import patch

from radar import feeds
from radar.archive import Archive
from tests.test_archive import NOW, dataset


class Recovery(unittest.TestCase):
    def test_week_only(self):
        with_db = Archive(":memory:")
        self.addCleanup(with_db.close)
        later = NOW + timedelta(days=4)
        with_db.ingest(dataset(), later)
        self.assertEqual(with_db.listing("today", later, True), [])
        self.assertEqual(len(with_db.listing("week", later)), 6)
        self.assertEqual(with_db.count_slots(), 0)
        self.assertEqual(with_db.listing("week", later + timedelta(days=4)), [])

    def test_only_verified_first_versions(self):
        def atom(version, date):
            return f'<entry><title>Test</title><link href="https://arxiv.org/abs/2606.12345v{version}"/><published>{date.isoformat()}</published><summary>Text</summary></entry>'

        xml = "<feed>" + atom(1, NOW - timedelta(days=5)) + atom(2, NOW) + "</feed>"
        with patch.object(feeds, "_get", return_value=(200, {}, xml.encode())):
            items = feeds.recent("arxiv", NOW)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].published_at, NOW - timedelta(days=5))

    def test_failure_keeps_rss_and_no_duplicate(self):
        from radar.sync import _recover

        db = Archive(":memory:")
        self.addCleanup(db.close)
        row = {"arxiv": {"ok": True, "total": 0}}
        db.ingest(dataset()[:1], NOW)
        with (
            patch("radar.sync.time.sleep"),
            patch.object(
                feeds, "recent", side_effect=[dataset()[:1], feeds.FeedError("HTTP 429", 60000)]
            ),
        ):
            _recover(db, NOW, row)
            self.assertIn("0 nuevos", row["arxiv"]["archive_note"])
            _recover(db, NOW, row)
        self.assertTrue(db.health()["arxiv"]["ok"])
        self.assertIn("429", db.health()["arxiv"]["archive_note"])
        self.assertEqual(db.conn.execute("select count(*) from publications").fetchone()[0], 1)

    def test_full_edition_skips_remote_archive(self):
        from radar.sync import _recover
        from tests.test_ten import eleven

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(eleven(), NOW)
        fixed = db.listing("today", NOW, True)
        with patch.object(feeds, "recent") as fetch:
            _recover(db, NOW, {"arxiv": {"ok": True, "total": 0}})
            fetch.assert_not_called()
        self.assertEqual(fixed, db.listing("today", NOW))

    def test_recovery_cannot_bypass_clarity_or_withdrawal(self):
        from dataclasses import replace

        from radar.explore import with_week

        db = Archive(":memory:")
        self.addCleanup(db.close)
        paper = dataset()[0]
        later = NOW + timedelta(days=4)
        db.ingest([paper], later)
        with patch("radar.castellano.brief", return_value={"summary": "Solo resumen"}):
            self.assertFalse(with_week(db, later, [])[0])
        db.ingest([replace(paper, text="The authors retract this paper.")], later)
        self.assertFalse(db.listing("week", later))
