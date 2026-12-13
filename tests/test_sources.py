import unittest

from radar import indexes
from radar.feeds import FeedError


class IndexTests(unittest.TestCase):
    def test_order_and_gaps(self):
        self.assertEqual(indexes.abstract({"slow": [2], "not": [1], "is": [0]}), "is not slow")
        for bad in ({"is": [0], "slow": [2]}, {"x": [0], "y": [0]}, {"a": [-1]}, {"x": [99999999]}):
            with self.assertRaises(ValueError):
                indexes.abstract(bad)

    def test_pubmed(self):
        xml = b"""<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>25</PMID><Article>
        <ArticleTitle>Prediction</ArticleTitle><ArticleDate><Year>2026</Year><Month>10</Month><Day>05</Day></ArticleDate>
        <Abstract><AbstractText>Not significant.</AbstractText></Abstract>
        <PublicationTypeList><PublicationType>Journal Article</PublicationType></PublicationTypeList>
        </Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/ABC</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>"""
        item = indexes.pubmed(xml).items[0]
        self.assertEqual(item.work_id, "doi:10.1234/abc")
        self.assertEqual(item.text, "Not significant.")
        self.assertFalse(indexes.pubmed(xml.replace(b"Journal Article", b"Meta-Analysis")).items)
        with self.assertRaises(FeedError):
            indexes.pubmed(b'<!DOCTYPE x [<!ENTITY a "b">]>' + xml)


class Comparisons(unittest.TestCase):
    def test_separate_maxima(self):
        from radar.castellano import brief
        from tests.test_plain import decision

        sentence = "The scheduler reduces latency by up to 16%, 32.5%, and 24% compared with Alpha, Beta, and Gamma, respectively."
        result = brief(decision(sentence))
        self.assertIn("máxima", result["summary"])
        self.assertIn("32,5%", result["summary"])
        self.assertIn("16%", result["summary"])
        self.assertIn("24%", result["summary"])
        for bad in ("Alpha, Beta, and Gamma", "16%, ", "respectively", "up to "):
            self.assertNotIn("máxima", brief(decision(sentence.replace(bad, "")))["summary"])


class PilotTests(unittest.TestCase):
    def test_optional_sources(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from radar.feeds import SOURCES
        from radar.settings import load

        with TemporaryDirectory() as folder:
            home = Path(folder)
            self.assertEqual(set(load(home, SOURCES).active), set(SOURCES))
            (home / "config.toml").write_text("[sources]\nrobotics=false\n")
            self.assertEqual(set(load(home, SOURCES).active), set(SOURCES) - {"robotics"})

    def test_offline_isolated(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock

        from radar.pilot import run

        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            home = Path(folder)
            update = Mock()
            self.assertEqual(run(home, True, update), 1)
            update.assert_not_called()
            self.assertFalse((home / "radar.sqlite3").exists())

    def test_retracted_or_malformed(self):
        import json

        row = dict(
            id="https://openalex.org/W123",
            doi="https://doi.org/10.4567/q",
            title="System",
            abstract_inverted_index={"Not": [0], "better": [1]},
            publication_date="2026-10-06",
            primary_location={"source": {"display_name": "Journal"}},
        )
        data = json.dumps(
            dict(
                meta={"count": 3},
                results=[
                    row,
                    dict(row, is_retracted=True),
                    dict(row, id="https://other.example/path"),
                ],
            )
        )
        batch = indexes.openalex("materials", data)
        self.assertEqual(len(batch.items), 1)
        self.assertEqual(batch.items[0].text, "Not better")
        self.assertEqual(batch.items[0].work_id, "doi:10.4567/q")


class Availability(unittest.TestCase):
    def test_empty_edition_is_not_invalid_xml(self):
        from radar.feeds import _parse

        data = b"<rss><channel><link>http://rss.arxiv.org/rss/cs.AI+cs.LG+cs.RO</link><pubDate>Sun, 13 Dec 2026 00:00:00 -0500</pubDate></channel></rss>"
        self.assertEqual(_parse("arxiv", data).total, 0)
        for bad in (
            data.replace(b"pubDate", b"x"),
            data.replace(b"</channel>", b"<item/></channel>"),
            b"<rss><channel/></rss>",
        ):
            with self.assertRaises(FeedError):
                _parse("arxiv", bad)

    def test_backoff(self):
        import time
        from unittest.mock import patch

        with (
            patch.object(
                indexes,
                "download",
                side_effect=[FeedError("HTTP 429", 2), b'{"results":[],"meta":{"count":0}}'],
            ) as get,
            patch.object(indexes.time, "sleep") as sleep,
        ):
            indexes.fetch("robotics", time.monotonic() + 15)
            self.assertEqual(get.call_count, 2)
            sleep.assert_any_call(2)
        with (
            patch.object(indexes, "download", side_effect=FeedError("HTTP 429", 3600)) as get,
            patch.object(indexes.time, "sleep"),
        ):
            with self.assertRaises(FeedError):
                indexes.fetch("efficiency", time.monotonic() + 15)
            self.assertEqual(get.call_count, 1)
