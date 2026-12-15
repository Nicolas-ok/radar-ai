import json
import unittest
from datetime import UTC, datetime

from radar import feeds
from radar.castellano import publishable
from radar.editorial import decide


class Discovery(unittest.TestCase):
    def test_discussion_is_not_a_remote_target(self):
        now = datetime.now(UTC)
        hit = dict(
            title="Show HN: A local tool that lets coding agents inspect build logs",
            story_text="",
            url="http://localhost/private",
            objectID="123456",
            points=4,
            created_at=now.isoformat(),
        )
        batch = feeds.discussions(
            "show_hn", json.dumps(dict(hits=[hit, dict(hit, objectID="evil")])).encode()
        )
        self.assertEqual(len(batch.items), 1)
        self.assertEqual(batch.items[0].url, "https://news.ycombinator.com/item?id=123456")
        self.assertEqual(batch.interest[batch.items[0].url], 4)
        self.assertTrue(publishable(decide(batch.items, now)[0]))

    def test_tool_announcement(self):
        from radar.core import Item

        now = datetime.now(UTC)
        i = Item(
            "1",
            "Lab",
            "lab",
            now,
            "https://openai.com/index/demo",
            None,
            "Introducing a speech model for live captions",
            "We are releasing a model that transcribes lectures while the speaker is still talking.",
            feed="openai",
        )
        d = decide([i], now)[0]
        self.assertEqual(d.status, "weekly")
        self.assertTrue(publishable(d))

    def test_duplicate(self):
        from radar.discovery import similar

        self.assertTrue(
            similar(
                "Orchid launches a new voice assistant",
                "New voice assistant from Orchid launches today",
            )
        )
        self.assertFalse(similar("A robot sorts glass", "A robot climbs stairs"))

    def test_lab_research_is_not_a_release(self):
        from radar.core import Item

        now = datetime.now(UTC)
        i = Item(
            "2",
            "Lab",
            "lab",
            now,
            "https://openai.com/index/example",
            None,
            "Small models can behave differently in winter",
            "We tested how temperature can change a speech model in northern climates.",
            feed="openai",
        )
        self.assertFalse(publishable(decide([i], now)[0]))

    def test_only_concrete_payload_can_rank_as_discussion(self):
        now = datetime.now(UTC)
        hit = dict(
            title="Coding agents can automate a complex software workflow",
            objectID="1234",
            created_at=now.isoformat(),
        )
        batch = feeds.discussions("hacker_news", json.dumps(dict(hits=[hit])).encode())
        self.assertFalse(publishable(decide(batch.items, now)[0]))

    def test_fresh_angle_beats_repeated_weekly_topic(self):
        from radar.archive import Card
        from radar.core import Decision, Item
        from radar.discovery import score

        now = datetime.now(UTC)
        item = Item(
            "x",
            "Lab",
            "news",
            now,
            "",
            None,
            "A robot moves heavy boxes",
            "A robotic arm can handle boxes.",
        )
        d = Decision(item, (item,), "weekly", (), (), item.text, 11, now)
        card = Card("x", d, False, False, 0, False, now, "test")
        self.assertGreater(score(card, 16, 1, 0), score(card, 130, 1, 5000))
        self.assertLessEqual(score(card, 12, 1, 10**9) - score(card, 12, 1, 0), 5.01)
        self.assertGreater(score(card, 12, 1.5, 0), score(card, 12, 0, 5000))

    def test_nearby_date_published_is_not_new_today(self):
        from datetime import timedelta
        from unittest.mock import Mock

        from radar.archive import Card
        from radar.explore import with_week
        from radar.preferences import Preferences
        from tests.test_plain import decision

        d = decision("The model reduced latency from 50 ms to 20 ms on a single phone.")
        from dataclasses import replace

        d = replace(d, published_at=datetime.now(UTC) - timedelta(days=2))
        c = Card("old", d, False, False, 0, False, d.published_at, "test")
        db = Mock()
        db.preferences.return_value = Preferences([])
        db.listing.return_value = []
        with unittest.mock.patch("radar.castellano.publishable", return_value=True):
            self.assertIn("old", with_week(db, datetime.now(UTC), [c])[1])

    def test_sections_depend_on_content(self):
        from dataclasses import replace

        from radar.core import Decision, Item
        from radar.discovery import section

        i = Item("1", "Any", "news", None, "", None, "Robot cleans a beach", "")
        d = Decision(i, (i,), "weekly", (), (), "", 11, None)
        self.assertEqual(section(d), "applied")
        self.assertEqual(section(replace(d, primary=replace(i, kind="journal"))), "research")
        self.assertEqual(
            section(replace(d, primary=replace(i, title="Local CLI for design files"))), "tools"
        )
