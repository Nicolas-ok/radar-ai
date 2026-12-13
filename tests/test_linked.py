import unittest

from radar.castellano import brief
from tests.test_plain import decision


class Linked(unittest.TestCase):
    def test_interleaved(self):
        for line in (
            "In simulation, navigation success increased from 21% with the previous controller to 76% with the new one.",
            "On the test set, accuracy improved from 21% for the baseline to 76% after training.",
            r"Accuracy increased from 21\% to 76\%.",
        ):
            s = brief(decision(line))
            self.assertIn("21%", s["summary"])
            self.assertIn("76%", s["summary"])
            self.assertIn(line, s["evidence"])
            self.assertTrue(s["use"])
            if "simulation" in line:
                self.assertIn("simulación", s["limit"])

    def test_parallel(self):
        line = "The new controller achieves 64% task success, compared with 30% for another controller and 12% for the baseline."
        result = brief(decision(line))
        for n in ("64%", "30%", "12%"):
            self.assertIn(n, result["summary"])

    def test_reject(self):
        for line in (
            "Accuracy improved from 71% for one group to 68% for another.",
            "Accuracy improved from 11% for adults to 133% for children.",
            "We expect accuracy to improve from 11% for one model to 54% for the next.",
            "Attack success increased from 24% with the old model to 37% with the new model.",
            "Accuracy improved from 18% for precision to 62% for recall.",
            "Accuracy improved from 18% for the baseline to 62% on a different dataset.",
            "Accuracy improved from 18% for the baseline to 62% but failed in testing.",
        ):
            self.assertFalse(brief(decision(line)).get("use"), line)

    def test_third_reference(self):
        s = brief(
            decision(
                "In simulation, grasp success improved from 28% with one option to 59% with two options, versus 46% for another method."
            )
        )
        self.assertIn("46%", s["summary"])
        self.assertIn("simulación", s["limit"])

    def test_speedup(self):
        text = r"In evaluation, we achieved a 2.4$\times$ inference speedup compared with the baseline."
        story = brief(decision(text))
        self.assertIn("2,4", story["summary"])
        self.assertIn(text, story["evidence"])
        self.assertIn("velocidad", story["summary"])
        for bad in (
            "We project a 3x inference speedup compared with the baseline.",
            "We achieved a 3x inference speedup compared with the baseline but accuracy fell.",
        ):
            self.assertFalse(brief(decision(bad)).get("use"))

    def test_cost_and_time_scope(self):
        line = "In tests the system achieved a 36% reduction in inference time compared with the previous method."
        result = brief(decision(line))
        self.assertIn("36%", result["summary"])
        self.assertIn(line, result["evidence"])
        self.assertTrue(result["use"])
        for bad in (
            "We expect a 24% reduction in training time compared with the earlier model.",
            "We achieved a 19% reduction in inference time and memory compared with the earlier model.",
        ):
            self.assertFalse(brief(decision(bad)).get("use"))

    def test_typography_keeps_quote(self):
        line = r"The system reduced peak memory by $23\%$ compared with the earlier method."
        result = brief(decision(line))
        self.assertIn("23%", result["summary"])
        self.assertIn(line, result["evidence"])

    def test_present_and_ranges(self):
        text = "In a simulated evaluation, task success rate increases from 34% to 79%."
        s = brief(decision(text))
        self.assertIn("simulación", s["limit"])
        self.assertIn("79%", s["summary"])
        line = "Our implementation reduces inference latency by 13--28% relative to the old model."
        r = brief(decision(line))
        self.assertIn("13%", r["summary"])
        self.assertIn("28%", r["summary"])
        self.assertIn(line, r["evidence"])

    def test_two_arms_not_one(self):
        text = "The method reduces peak memory consumption by up to 27% compared with one model and 14% compared with another model."
        result = brief(decision(text))
        self.assertIn("27%", result["summary"])
        self.assertIn("14%", result["summary"])
        self.assertIn("hasta", result["summary"])

    def test_factor_processing(self):
        text = "The system runs 6x faster than the previous implementation."
        result = brief(decision(text))
        self.assertIn("velocidad", result["summary"])
        self.assertIn("6", result["summary"])

    def test_scope_of_pairs(self):
        for text in (
            "On two benchmarks accuracy improves from 40% to 60% and from 10% to 42%.",
            "In one pair accuracy rises from 54% to 92%.",
            "In one subset accuracy rose from 50% to 99%.",
        ):
            self.assertFalse(brief(decision(text)).get("use"), text)

    def test_same_metric_two_conditions(self):
        text = "The model achieves 92% accuracy on training data and 54% on new data."
        result = brief(decision(text))
        self.assertFalse(result.get("use"), result)

    def test_bound_precedes_article(self):
        line = (
            "Our method delivers up to a 2.1x training speedup over the reference implementation."
        )
        s = brief(decision(line))
        self.assertIn("hasta 2,1", s["summary"])
        self.assertIn("máxim", s["limit"])
