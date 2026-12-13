import unittest
from dataclasses import replace

from radar.castellano import brief
from tests.test_plain import decision


class Relations(unittest.TestCase):
    def story(self, text):
        d = decision(text)
        result = brief(d)
        self.assertTrue(result.get("use"), result)
        self.assertIn(text, result["evidence"])
        self.assertLessEqual(len(result["title"]), 72)
        return result

    def test_names(self):
        for term in ("pass rate", "correctness", "fraction of correct answers"):
            s = self.story(f"On the test set, the new model raises {term} from 47% to 63%.")
            self.assertIn("47%", s["summary"])
            self.assertIn("63%", s["summary"])

    def test_time_ranges(self):
        s = self.story("The scheduler reduced execution time by 9.2–31% relative to the baseline.")
        self.assertIn("9,2%", s["summary"])
        self.assertIn("31%", s["summary"])

    def test_bound(self):
        s = self.story("The system ran with up to 18% lower latency than the previous model.")
        self.assertIn("hasta", s["summary"])
        self.assertIn("promedio", s["limit"])

    def test_level_not_gain(self):
        s = self.story("The model reached 85% accuracy on held-out data and 75% F1.")
        self.assertIn("85%", s["summary"])
        self.assertNotIn("75%", s["summary"])
        self.assertNotIn("mejor", s["summary"])

    def test_abstain(self):
        for text in (
            "We aim to reach 97% accuracy.",
            "The method never achieved 93% accuracy.",
            "The model reached 91% balanced accuracy.",
            "The model reached 81% F1.",
            "The model achieved 104% accuracy.",
            "The model achieved 90% accuracy gains.",
            "The model achieved 90% accuracy, but failed in independent trials.",
            "The model achieved 81% to 93% accuracy.",
            "We cut runtime by 31-9% compared with the baseline.",
            "The model reduced runtime by 12–110% compared with the baseline.",
            "We did not improve correctness from 30% to 90%.",
        ):
            self.assertFalse(brief(decision(text)).get("use"), text)

    def test_omitted_condition(self):
        d = decision("The program reached 88% accuracy.")
        d = replace(
            d,
            primary=replace(
                d.primary,
                text="The program reached 88% accuracy. But it failed in every replication.",
            ),
        )
        self.assertFalse(brief(d).get("use"))

    def test_comparison_must_hold_together(self):
        for text in (
            "Our model reached 54% accuracy versus 115%.",
            "The system reaches 85% accuracy versus just 10% on a separate task.",
            "The classifier reached 50% accuracy but the old system had 70%.",
        ):
            self.assertFalse(brief(decision(text)).get("use"))
        s = self.story("The test ran faster (25.7 ms vs. 63.4 ms per request).")
        self.assertIn("25,7 milisegundos", s["summary"])
        self.assertNotIn("63,4%", s["summary"])

    def test_noun_not_prediction(self):
        s = self.story(
            "Our model reduced expected calibration error by 20% and false negative rate by up to 40% compared with the baseline."
        )
        self.assertIn("40%", s["summary"])
        self.assertNotIn("20%", s["summary"])
        self.assertFalse(
            brief(decision("We expected to reduce the false negative rate by 40%.")).get("use")
        )

    def test_subject_grounding(self):
        d = decision("The model reached 91% accuracy on the evaluation.")
        d = replace(
            d,
            primary=replace(
                d.primary, title="Speech recognition", text="A diagnosis can be wrong. " + d.passage
            ),
        )
        self.assertIn("voz", brief(d)["title"].lower())

    def test_abbreviation(self):
        text = "The system ran faster (5 s vs. 9 s per image)."
        d = replace(decision(text), passage=text.split("9")[0].rstrip())
        self.assertIn(text, brief(d)["evidence"])
        self.assertNotIn("use", brief(replace(d, passage="The system ran faster")))
        self.assertFalse(brief(decision("It ran faster (2 s vs. 16 ms per sample).")).get("use"))

    def test_count(self):
        text = "The model wins in 7 of the 11 experiments."
        self.assertIn("7 de 11", self.story(text)["summary"])
        self.assertFalse(brief(decision(text.replace("7", "15"))).get("use"))

    def test_limited_comparator(self):
        s = self.story(
            "The classifier achieves an accuracy of 61% over 19 trials, higher than the reference and at least as high as the second system."
        )
        self.assertIn("61%", s["summary"])
        self.assertNotIn("mejor", s["summary"])
        self.assertFalse(brief(decision("The system achieved at least 61% accuracy.")).get("use"))
