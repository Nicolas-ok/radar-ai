import unittest
from dataclasses import replace

from radar.castellano import edition_brief, publishable
from radar.i18n import using
from tests.test_scoped_results import study

MISSION = "In outdoor navigation trials, the controller improved average task success by 18% and reduced interventions per mission by 22% relative to standard navigation baselines."
TOOLS = "On 84 tasks, the agent matched the strongest retrieval baseline in aggregate success while reducing visible tools from 70 to two per step and reducing token usage by about 61% relative to all-tools exposure."
STOP = "On the 95-question test split, a semantic stopper reduced operational tokens by 27% relative to a fixed iteration cap at parity quality (Delta-IS = -0.012, p = 0.67), whereas the quality-gated variant was counter-productive because its per-round judging dominates cost."
TRANSFER = "In robot manipulation, success improved from 40% to 74% in simulation and from 20% to 53% in the real world."
MUTATION = "In software testing, the mutation strategy reduced average detection rates from 88% to 49% compared to conventional methods."
CHECK = "For factuality checking, the method reduced token usage by over 56% compared to unguided open-ended reasoning, and achieved competitive performance against more expensive alternatives across three benchmarks."


class Joint(unittest.TestCase):
    def test_scopes(self):
        for line, es, en in [
            (MISSION, "por misión", "per mission"),
            (TOOLS, "todas las herramientas", "all tools"),
            (STOP, "cada ronda", "each round"),
            (TRANSFER, "simulación", "simulation"),
            (MUTATION, "mutaciones", "mutations"),
            (CHECK, "más costosas", "more expensive"),
        ]:
            for lang, expected in [("es", es), ("en", en)]:
                with self.subTest(line=line, lang=lang), using(lang):
                    d = study(line)
                    self.assertTrue(publishable(d))
                    s = edition_brief(d)
                    self.assertTrue(s["headline"])
                    self.assertIn(expected, s["summary"])
                    self.assertIn(line, s["evidence"])

    def test_guards(self):
        from radar.joint import combined

        for text in [
            MISSION.replace("improved", "did not improve"),
            TRANSFER.replace("53%", "150%"),
            TOOLS.replace("about", "at most"),
            STOP.split(", whereas")[0] + ".",
            CHECK + " However, precision fell on unseen examples.",
            MISSION.replace("relative to", "unrelated to"),
        ]:
            self.assertIsNone(combined(study(text)), text)
        self.assertIsNone(combined(replace(study(TOOLS), status="withdrawn")))

    def test_distinct_baselines_and_regression(self):
        line = (
            "The classifier increased accuracy by 7% compared with manual review "
            "but increased latency by 19% compared with the previous model."
        )
        with using("es"):
            s = edition_brief(study(line))
            self.assertIn("7% frente a la revisión manual", s["summary"])
            self.assertIn("19% frente al modelo anterior", s["summary"])
            self.assertIn("latencia", s["headline"])
            self.assertTrue(publishable(study(line)))

    def test_ambiguous_prior_result(self):
        from radar.joint import combined

        for line in (
            "Earlier studies reported that " + MISSION,
            "Although accuracy fell, " + TOOLS,
            STOP.replace("p = 0.67", "quality deteriorated"),
            TRANSFER.replace("40%", "0%").replace("74%", "0%"),
        ):
            self.assertIsNone(combined(study(line)))
