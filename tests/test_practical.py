import unittest
from datetime import UTC, datetime

from radar.archive import Archive
from radar.castellano import edition_brief
from radar.core import Item
from radar.explore import with_week
from radar.feeds import FeedError, _parse
from radar.i18n import using
from radar.reader import detail


class Practical(unittest.TestCase):
    def test_weekly_edition(self):
        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)

        def post(key, title, text):
            return Item(
                key,
                "Author",
                "news",
                now,
                f"https://simonwillison.net/2026/Jun/2/{key}/",
                None,
                title,
                text,
                feed="willison",
            )

        body = "I use an AI assistant to turn meeting notes into decisions and flag missing owners."
        db.ingest(
            [
                post("notes", "How I prepare my weekly review", body),
                post(
                    "off",
                    "Open source tools for local coding",
                    "The new compiler can run faster on desktop computers.",
                ),
                post("sale", "How I prepare for meetings with AI", body + " Buy now."),
            ],
            now,
        )
        with using("en"):
            front, _ = with_week(db, now, [], curated=True)
            self.assertEqual([c.decision.primary.text for c in front], [body])
            info = edition_brief(front[0].decision)
            self.assertNotIn("RADAR prompt", detail(front[0], info))
            self.assertNotIn(info["task"], info["evidence"])
        with using("es"):
            self.assertFalse(with_week(db, now, [], curated=True)[0])
            cards, _ = with_week(db, now, [], curated=True, bilingual=True)
            self.assertIn("meetings", edition_brief(cards[0].decision)["task"])

    def test_feed_body_and_origin(self):
        data = b"""<rss xmlns:content="urn:test"><channel><item>
        <title>How I check drafts with an AI assistant</title>
        <link>https://creatoreconomy.so/p/check</link>
        <pubDate>Tue, 01 Dec 2026 12:00:00 GMT</pubDate>
        <description>Brief teaser</description>
        <content:encoded>I compare every draft against the original interview notes.</content:encoded>
        </item></channel></rss>"""
        batch = _parse("peter_yang", data)
        self.assertIn("interview notes", batch.items[0].text)
        with self.assertRaises(FeedError):
            _parse("peter_yang", data.replace(b"creatoreconomy.so/", b"creatoreconomy.so.invalid/"))

    def test_distinct_stories_can_share_a_task(self):
        now = datetime.now(UTC)
        db = Archive(":memory:")
        self.addCleanup(db.close)
        items = [
            Item(
                "first",
                "Author",
                "news",
                now,
                "https://creatoreconomy.so/p/inbox",
                None,
                "How I triage my inbox with AI",
                "I use an AI assistant to separate customer requests from newsletters.",
                feed="peter_yang",
            ),
            Item(
                "second",
                "Writer",
                "news",
                now,
                "https://harper.blog/2026/11/02/alerts/",
                None,
                "A live demo of daily notifications",
                "For example, my AI assistant groups alerts by deadline and project.",
                feed="harper",
            ),
        ]
        db.ingest(items, now)
        with using("en"):
            self.assertEqual(len(db.listing("week", now)), 2)
            front, _ = with_week(db, now, [], curated=True)
            self.assertEqual(len(front), 2)

    def test_chapters_only_from_source(self):
        from radar.practice import chapters

        self.assertEqual(chapters("Published (12:34) today."), [])
        self.assertEqual(
            chapters("(00:00) Introduction (03:18) Testing the workflow (09:52) Outro"),
            ["(00:00) Introduction", "(03:18) Testing the workflow"],
        )

    def test_complete_quoted_task(self):
        from radar.discovery import lead

        body = (
            "I recorded a short video of myself drawing a simple flowchart. "
            "I gave the clip to an AI assistant and asked: “Describe the steps. Flag any missing connections.” "
            "The first pass was incomplete."
        )
        item = Item(
            "clip",
            "Author",
            "news",
            datetime.now(UTC),
            "",
            None,
            "How I use video to document a process",
            body,
        )
        self.assertTrue(lead(item).endswith("connections.”"))

    def test_advice_without_a_technical_headline(self):
        from radar.practice import task

        def article(text):
            return Item(
                "advice",
                "Writer",
                "news",
                datetime.now(UTC),
                "",
                None,
                "The ritual before my weekly review",
                text,
            )

        body = "We review the previous sprint every Wednesday. " * 22
        tip = "Before you ask an AI assistant to analyze the backlog, ask for two methods and their limitations."
        self.assertTrue(task(article(body + tip)))
        self.assertFalse(task(article(body + "Our company reported a new AI investment.")))
        self.assertFalse(
            task(article("How I use an inbox to organize receipts. Imagen generada con IA."))
        )

    def test_first_person_spanish(self):
        from radar.practice import task

        text = "Construí una automatización con IA para comparar los requisitos con las notas de entrevistas."
        item = Item(
            "retro", "Autora", "news", datetime.now(UTC), "", None, "Lo que aprendí este mes", text
        )
        with using("es"):
            self.assertIn("interviews", task(item))

    def test_unrelated_footer_does_not_change_task(self):
        from radar.practice import task

        content = "I use an AI assistant to sort my inbox and flag urgent requests. "
        item = Item(
            "mail",
            "Author",
            "news",
            datetime.now(UTC),
            "",
            None,
            "How I handle incoming mail",
            content * 17 + "See our customer interviews.",
        )
        with using("en"):
            self.assertIn("inbox", task(item))

    def test_illustration_caption_is_not_a_request_to_summarize(self):
        from radar.practice import task

        text = "This tutorial shows how to process images with an AI system. Figure 3 summarizes the architecture."
        item = Item(
            "figure",
            "Author",
            "news",
            datetime.now(UTC),
            "",
            None,
            "Analyzing images in a sensor network",
            text,
        )
        with using("en"):
            self.assertEqual("media", task(item))
