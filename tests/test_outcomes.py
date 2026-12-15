from unittest import TestCase

from radar.castellano import edition_brief, publishable
from radar.i18n import using
from tests.test_plain import decision


class Outcomes(TestCase):
    def check(self, text, es, en):
        d = decision(text)
        self.assertTrue(publishable(d), text)
        for lang, expected in [("es", es), ("en", en)]:
            with using(lang):
                b = edition_brief(d)
                self.assertIn(text, b["evidence"])
                self.assertIn(expected, b["summary"])
                self.assertTrue(all(b.get(k) for k in ("context", "use", "limit")))

    def test_qualified_resources(self):
        self.check(
            r"In a field trial the controller cut training time by over $31.4\%$ compared to the previous system.",
            "más de un 31,4%",
            "more than 31.4%",
        )
        self.check(
            "An experiment showed a reduction in energy consumption of up to 32% relative to the reference.",
            "hasta un 32%",
            "up to 32%",
        )
        self.check(
            "The new system matched the baseline with 28% fewer parameters.",
            "28% menos",
            "28% fewer",
        )

    def test_points(self):
        self.check(
            "On a planning test the intervention improved success rate by 8.6 percentage points over the baseline.",
            "8,6 puntos porcentuales",
            "8.6 percentage points",
        )
        self.check(
            "Tests show a gain of 12 percentage points in accuracy over the original method.",
            "12 puntos porcentuales",
            "12 percentage points",
        )

    def test_many_metrics_one_bound(self):
        self.check(
            r"Our experiments show higher accuracy while reducing \textbf{training time by 22.7\%} compared to the baseline.",
            "22,7%",
            "22.7%",
        )

    def test_abstain(self):
        from radar.outcomes import recover

        for text in (
            "The model may cut training time by over 30% versus the baseline.",
            "We claim a reduction in energy consumption of up to 110% relative to the reference.",
            "The baseline achieved 20% fewer parameters on paper but performed worse in practice.",
            "We report a gain of 7 points in accuracy over the previous model.",
            "We report a gain of 7 percentage points in attack success rate over the previous model.",
            "The new model cut training time by over 30% versus A and 8% versus B.",
            "We cut training time by over 30% compared with the baseline. However, performance degraded.",
            "An energy reduction of 6% was targeted.",
            "A 50% reduction in energy consumption was predicted for a simulation.",
        ):
            self.assertIsNone(recover(decision(text)), text)

    def test_normalized_factor(self):
        self.check(
            r"On five benchmarks, the network reduces operational carbon emissions by $3.2\times$ on average.",
            "factor de 3,2",
            "factor of 3.2",
        )

    def test_two_units(self):
        self.check(
            "In the study the method matches the baseline with 35% fewer active parameters and 17% lower inference latency.",
            "35% menos de parámetros activos",
            "17%",
        )
        self.check(
            "We measured a 12% decrease in energy consumption and a 16% reduction in training time.",
            "16%",
            "12%",
        )

    def test_metrics_with_modifiers(self):
        self.check(
            "A new interface increases average pass rate by 9 percentage points over manual control.",
            "9 puntos porcentuales",
            "9 percentage points",
        )

    def test_subject_is_from_evidence(self):
        from dataclasses import replace

        d = decision(
            "On the test set the new method cut training time by over 28% compared with the reference."
        )
        d = replace(d, primary=replace(d.primary, title="Speech recognition in factories"))
        self.assertIn("voz", edition_brief(d)["title"])
        with using("en"):
            self.assertIn("speech", edition_brief(d)["title"].lower())

    def test_speed_vs_duration(self):
        self.check(
            "On seven datasets the algorithm delivered a 5x reduction in inference latency.",
            "factor de 5",
            "factor of 5",
        )
        self.check(
            "The method delivered up to 4.3x faster inference than the baseline.",
            "hasta 4,3 veces",
            "up to 4.3 times",
        )

    def test_keep_change_bound_to_its_metric(self):
        from radar.outcomes import recover

        for line in (
            "The team expects a 20% reduction in runtime relative to the reference.",
            "The model cut inference time and memory by over 40% compared to the previous approach.",
            "In trials, 30% lower memory usage came at the expense of quality.",
            "Compared with our system, the baseline cut inference time by over 33%.",
            "A previous study obtained a 40% reduction in inference cost compared with the baseline.",
            "The approach delivered 3x faster inference but errors doubled in the test.",
            "The benchmark showed 8x faster inference than the baseline with a drop in accuracy.",
        ):
            self.assertIsNone(recover(decision(line)), line)

    def test_throughput_is_not_time_saved(self):
        self.check(
            r"In the experiments our system achieves up to 3\times higher throughput than the previous system.",
            "hasta 3 veces",
            "up to 3 times",
        )
        from radar.outcomes import recover

        for bad in (
            "We project up to 5x higher throughput than the baseline.",
            "The test achieved 1.2x higher throughput but reduced quality.",
            "We report 2x higher throughput and 5x higher memory usage than the baseline.",
        ):
            self.assertIsNone(recover(decision(bad)))

    def test_direction_and_qualifiers(self):
        from radar.outcomes import recover

        for bad in (
            "We did not measure a 30% reduction in memory usage in the test.",
            "Tests show a reduction in memory usage of 28% to 53%.",
            "The published baseline reduced cost by over 30% in tests.",
            "Test results show only a 29% reduction in runtime.",
            "In experiments the accuracy rose by over 20 percentage points on the validation set but fell on unseen examples.",
        ):
            self.assertIsNone(recover(decision(bad)))

    def test_visible_tradeoff(self):
        d = decision(
            "In tests the smaller system delivered up to 6x faster inference than the baseline with a slight accuracy loss."
        )
        for lang, word in (("es", "perdió"), ("en", "lost")):
            with using(lang):
                b = edition_brief(d)
                self.assertIn(word, b["summary"])
                self.assertIn(word, b["title"])
        from radar.outcomes import recover

        self.assertIsNone(
            recover(
                decision(
                    "In tests the smaller system delivered up to 6x faster inference than the baseline with substantial accuracy loss."
                )
            )
        )
