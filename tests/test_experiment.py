import unittest
from dataclasses import replace

from radar.castellano import edition_brief, publishable
from radar.i18n import using
from tests.test_scoped_results import study

SIM = (
    "In a simulation, gating reduced measured per-turn tool tokens by 62%. "
    "Latency and cost are projections, not measured results."
)
CONFIG = (
    "Fast-2 matches Full-2 accuracy with 18% fewer calls on Atlas and 22% fewer on Birch. "
    "Fast-6 matches Full-6 accuracy while using 34% fewer model calls on Atlas and 41% fewer on Birch."
)
TASK = "Across 65 scenarios, our agent increased script generation success from 42% to 79%."
REGIME = (
    "In the short and matched memory regimes, the adaptive controller outperformed the baseline with tracking-error reductions of 8 and 13 percentage points, respectively. "
    "In the long memory regime, the advantage disappears."
)
HW = "The compiler achieves up to 12% higher throughput than other compilers on Card A and up to 28% on Card B."
RANGE = "On periodic tasks, replay reduced monthly token consumption by 61.2%--91.4%."
TERM = "In a test of 87 queries, the model improved intent accuracy from 32% to 64%."
ADVERSE = "In four tests, the specific prompt reduced cumulative regret by 14% on Alpha relative to Linear. However, generic prompts increased regret on both environments."


class Experiment(unittest.TestCase):
    def test_readings(self):
        for text, es, en in [
            (SIM, "proyecciones", "projections"),
            (CONFIG, "Full-6", "Full-6"),
            (TASK, "generación de scripts", "script generation"),
            (REGIME, "memoria larga", "long memory"),
            (HW, "hasta un 28%", "up to 28%"),
            (RANGE, "61,2%", "61.2%"),
            (TERM, "intención", "intent"),
            (ADVERSE, "genéric", "generic"),
        ]:
            for lang, token in [("es", es), ("en", en)]:
                with self.subTest(text=text, lang=lang), using(lang):
                    d = study(text)
                    self.assertTrue(publishable(d))
                    s = edition_brief(d)
                    self.assertTrue(s.get("headline"))
                    self.assertIn(token.lower(), s["summary"].lower())
                    self.assertIn(text, " ".join(s["evidence"][1:]))

    def test_reject(self):
        from radar.experiment import describe

        for text in [
            TASK.replace("increased", "might have increased"),
            TASK.replace("79%", "130%"),
            TASK.replace("79%", "11%"),
            TASK + " However, it failed in production.",
            SIM.replace("reduced measured", "projects a reduction in"),
            CONFIG.replace("41%", "141%"),
            HW.replace("Card B", "Card A"),
            REGIME.split(". ")[0] + ".",
            RANGE.replace("61.2", "99.9"),
        ]:
            self.assertIsNone(describe(study(text)), text)
        self.assertIsNone(describe(replace(study(TASK), status="withdrawn")))

    def test_projections_never_promoted(self):
        for prefix in ["We project that ", "We estimate that ", "Earlier work predicted that "]:
            d = study(prefix + "the model improved script generation success from 22% to 65%.")
            self.assertFalse(publishable(d))

    def test_bounded_gains(self):
        line = "Across code-generation benchmarks, the system improves accuracy by up to 6.5% over prior baselines while reducing inference cost by up to 14%."
        with using("es"):
            s = edition_brief(study(line))
            self.assertIn("mejora de hasta un 6,5%", s["summary"])
            self.assertIn("hasta un 14%", s["summary"])
            self.assertIn("máximos", s["limit"])

    def test_background_is_not_counterevidence(self):
        for t in (
            "Inference works but costs grow. " + CONFIG,
            RANGE + " A degradation strategy handles unavailable tools.",
        ):
            self.assertTrue(publishable(study(t)))

    def test_local_contradiction(self):
        from radar.experiment import describe

        for t in (
            CONFIG + " However, quality fell in production.",
            RANGE + " Accuracy degraded.",
            TASK + " The gain was not statistically significant.",
            TASK.replace("Across", "If evaluated across"),
        ):
            self.assertIsNone(describe(study(t)))

    def test_negative_or_hypothetical_failures(self):
        for tail in (
            " No training runs showed divergence.",
            " Future tests could reveal collapse.",
            " We prevented divergence during training.",
        ):
            with using("en"):
                s = edition_brief(study(REGIME + tail))
                self.assertNotIn("training runs also failed", s["summary"])
        with using("en"):
            s = edition_brief(
                study(REGIME + " Three out of eight training runs showed divergence.")
            )
            self.assertIn("training runs also failed", s["summary"])
