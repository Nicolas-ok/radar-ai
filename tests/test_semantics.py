from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from radar import semantic, settings
from radar.archive import Archive
from radar.castellano import brief, edition_brief
from tests.test_plain import decision


class Semantic(TestCase):
    def setUp(self):
        self.d = decision("The model reached 82% accuracy on an independent test set.")
        self.d = replace(self.d, primary=replace(self.d.primary, title="Dictation on the move"))
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)

    def test_opt_in(self):
        with TemporaryDirectory() as root:
            home = Path(root)
            self.assertFalse(settings.load(home, ["arxiv", "mit", "deepmind", "openai"]).semantic)
            (home / "config.toml").write_text("[preferences]\nsemantic = 'true'")
            with self.assertRaises(ValueError):
                settings.load(home, ["arxiv"])

    def test_guardrails(self):
        for result in [
            ("speech", 0.499, 0.01),
            ("speech", 0.65, 0.64),
            ("other", 0.91, 0.1),
            ("speech", float("nan"), 0.1),
        ]:
            self.assertIsNone(semantic.accept(result))
        self.assertEqual(semantic.accept(("speech", 0.58, 0.28)), "speech")
        for t in [
            "Speech recognition",
            "Speech recognition and machine translation",
            "We do not study speech recognition",
            "Evaluation of video generation models",
        ]:
            self.assertFalse(
                semantic.candidate(replace(self.d, primary=replace(self.d.primary, title=t)))
            )

    @patch("radar.semantic.infer", return_value=[("speech", 0.63, 0.31)])
    def test_same_evidence_no_rank_change(self, infer):
        self.db.prepare([self.d], False)
        infer.assert_not_called()
        self.db.prepare([self.d], True)
        self.db.prepare([self.d], True)
        infer.assert_called_once()
        s = self.db.reading(self.d)
        self.assertEqual(s["semantic"], "speech")
        self.assertIn("82%", s["summary"])
        self.assertEqual(s["fact"], brief(self.d)["fact"])
        self.assertIn(self.d.passage, s["evidence"])
        corrected = replace(self.d, primary=replace(self.d.primary, text="Updated source"))
        self.assertNotIn("semantic", self.db.reading(corrected) or {})

    @patch("radar.semantic.infer", return_value=[("speech", 0.6, 0.21)])
    def test_abstention_is_still_abstention(self, _):
        d = decision("An unfamiliar score improved by 33% compared with previous work.")
        d = replace(d, primary=replace(d.primary, title="Dictation in noisy settings"))
        self.db.prepare([d], True)
        result = self.db.reading(d)
        self.assertTrue(result["uncertain"])
        self.assertNotIn("use", result)
        self.assertNotIn("33%", result["summary"])

    def test_missing_runtime(self):
        with patch("radar.semantic.ROOT", Path("/nonexistent.example")):
            self.db.prepare([self.d], True)
            self.assertEqual(self.db.reading(self.d), edition_brief(self.d))

    @patch("radar.semantic.infer", return_value=[("design", 0.91, 0.28)])
    def test_similarity_alone_is_not_evidence(self, _):
        d = replace(
            self.d, primary=replace(self.d.primary, title="Extracting text from scanned images")
        )
        self.db.prepare([d], True)
        self.assertNotIn("semantic", self.db.reading(d))

    def test_catalog(self):
        from radar._minilm import CATALOG

        self.assertEqual(set(CATALOG), set(semantic.TASKS))
        self.assertEqual(set(CATALOG), set(semantic.ANCHORS))

    @patch("radar.semantic.infer", return_value=[("sound", 0.83, 0.22)])
    def test_background_is_not_a_goal(self, _):
        item = replace(
            self.d.primary,
            title="Measuring rhythm",
            text="Speech synthesis is popular. We audit a benchmark for music perception. "
            + self.d.passage,
        )
        d = replace(self.d, primary=item)
        self.db.prepare([d], True)
        self.assertNotIn("semantic", self.db.reading(d))

    @patch("radar.semantic.infer", return_value=[("speech", 0.81, 0.32)])
    def test_follow_never_promoted(self, _):
        from radar.archive import Card
        from radar.reader import detail
        from tests.test_archive import NOW

        d = replace(self.d, status="follow", score=0)
        card = Card("sample", d, False, False, 0, False, NOW, "")
        self.db.prepare([d], True)
        s = self.db.reading(d)
        self.assertEqual(s["summary"], brief(d)["summary"])
        self.assertIn("Tema sugerido · MiniLM", detail(card, s))
        self.assertEqual(d.status, "follow")
