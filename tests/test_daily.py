import json
import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

from radar import feeds
from radar.archive import Card
from radar.core import Decision, Item
from radar.explore import with_week
from radar.i18n import using
from radar.preferences import Preferences


class Daily(unittest.TestCase):
    def test_language_before_selection(self):
        now = datetime.now(UTC)

        def story(key, hours, read=False, feed="willison"):
            at = now - timedelta(hours=hours)
            i = Item(
                key, "Example", "news", at, "", None, key, "Original excerpt.", feed=feed
            )
            return Card(
                key,
                Decision(i, (i,), "weekly", (), (), i.text, 11, at),
                read,
                False,
                0,
                False,
                now,
                "test",
            )

        db = Mock()
        db.preferences.return_value = Preferences([])
        db.listing.return_value = [
            story("Industrial robots assemble circuit boards", 86),
            story("New materials for lighter airplanes", 1, True),
            story("Coding agents test software", 12),
            story("Los robots clasifican envases", 1, feed="xataka_ai"),
        ]
        for lang in ("es", "en"):
            with using(lang):
                cards, _ = with_week(db, now, [])
                self.assertEqual(
                    [c.key for c in cards],
                    ["Coding agents test software", "Industrial robots assemble circuit boards"]
                    if lang == "en" else ["Los robots clasifican envases"],
                )

    @patch("radar.feeds._get")
    def test_relay(self, get):
        stream = "feed/" + feeds.SOURCES["robot_report"].url
        row = dict(
            origin=dict(streamId=stream),
            alternate=[dict(href="https://www.therobotreport.com/new-robot/")],
            title="Test robot",
            summary=dict(content="New report."),
            published=1700000000000,
        )
        for url in ("https://www.therobotreport.com/new-robot/", "https://example.org/false"):
            row["alternate"][0]["href"] = url
            get.side_effect = [
                feeds.FeedError("HTTP 403"),
                (200, {}, json.dumps(dict(id=stream, items=[row])).encode()),
            ]
            if "example.org" in url:
                with self.assertRaises(feeds.FeedError):
                    feeds.fetch("robot_report")
            else:
                batch = feeds.fetch("robot_report")
                self.assertEqual(batch.items[0].url, url)
                self.assertTrue(batch.warnings)

    def test_metric_only_stays_in_archive_even_when_pinned(self):
        from radar.archive import Archive
        from tests.test_archive import NOW, ready_dataset

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(ready_dataset()[:1], NOW)
        for lang in ("en", "es"):
            with using(lang):
                pinned = db.listing("today", NOW, True)
                self.assertTrue(pinned)
                self.assertFalse(with_week(db, NOW, pinned, curated=True)[0])
                self.assertTrue(db.listing("week", NOW))

    def test_community_excerpt_needs_new_specific_information(self):
        from radar.explore import _connected

        title = "Open-source tool for warehouse inventory"
        self.assertFalse(_connected(title, "It is an open-source tool for warehouse inventory."))
        self.assertFalse(_connected(title, "We launched the company in late spring."))
        self.assertTrue(_connected(title, "Warehouse staff scan inventory codes with a phone."))

    def test_unclassified_recap_needs_stronger_interest(self):
        from dataclasses import replace

        now = datetime.now(UTC)
        item = Item("1", "Example", "news", now, "", None,
                    "Local testing tools for software teams",
                    "The editor checks changes before publication.", feed="willison")
        d = Decision(item, (item,), "weekly", (), (), item.text, 11, now)
        card = Card("1", d, False, False, 0, False, now, "test")
        db = Mock()
        db.preferences.return_value = Preferences([])
        with using("en"), patch("radar.explore.topics", return_value=()), patch(
            "radar.discovery.score", return_value=56
        ):
            db.listing.return_value = [card]
            self.assertTrue(with_week(db, now, [], curated=True)[0])
            old = replace(d, published_at=now - timedelta(days=2))
            db.listing.return_value = [replace(card, decision=old)]
            self.assertFalse(with_week(db, now, [], curated=True)[0])
