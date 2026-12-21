import unittest
from dataclasses import replace

from radar.castellano import edition_brief, publishable
from radar.i18n import using
from radar.reader import reading_text
from tests.test_code_release import PAPER
from tests.test_plain import decision

TIME = (
    "The scheduler reduced deployment time by up to 32.7% compared to manual deployment, "
    "with 12.4% lower inference latency on average."
)
SPLIT = (
    "With 250-entry lists, the system reduced word error rate by 14% on three public test sets "
    "and by 27% on private test sets, relative to non-biasing baselines."
)
LOSS = (
    "On two unseen products, the simulator fails to generalize, with errors "
    "approximately 3.5x and 2.1x those of their respective best baselines."
)


def study(line):
    return replace(
        decision(line), status="eligible", primary=replace(PAPER, text=line), passage=line
    )


class ScopedResults(unittest.TestCase):
    def test_both_languages_keep_scope(self):
        for line, es, en in [
            (TIME, ("hasta 32,7%", "12,4%", "promedio"), ("up to 32.7%", "12.4%", "average")),
            (
                SPLIT,
                ("250", "14%", "públic", "27%", "privad"),
                ("250", "14%", "public", "27%", "private"),
            ),
            (LOSS, ("3,5", "2,1", "aproximadamente"), ("3.5", "2.1", "approximately")),
        ]:
            d = study(line)
            with self.subTest(line=line):
                self.assertTrue(publishable(d))
                for lang, words in [("es", es), ("en", en)]:
                    with using(lang):
                        story = edition_brief(d)
                        self.assertIn(line, story["evidence"])
                        for word in words:
                            self.assertIn(word, reading_text(story))
                        self.assertTrue(story["limit"])

    def test_reject_ambiguous_claims(self):
        from radar.results import measured_result

        for line in (
            TIME.replace("reduced", "could reduce"),
            TIME.replace("manual deployment", "an estimate"),
            TIME.replace("on average", "in one run"),
            "Prior work reported: " + TIME,
            SPLIT.replace("private", "public"),
            LOSS.replace("errors", "scores"),
            "We did not find a significant effect. " + TIME,
        ):
            self.assertIsNone(measured_result(study(line)), line)
        d = study(TIME)
        for bad in (
            replace(d, status="follow"),
            replace(d, passage=TIME[:-6]),
            replace(d, primary=replace(PAPER, text="")),
        ):
            self.assertIsNone(measured_result(bad))

    def test_unrelated_condition_does_not_negate_the_comparison(self):
        from radar.results import measured_result

        story = measured_result(study(SPLIT + " Without a list, we also measured runtime."))
        self.assertIsNotNone(story)
        self.assertIsNone(
            measured_result(study(SPLIT + " However, this finding was not significant."))
        )

    def test_plain_keeps_the_second_reference(self):
        from radar.archive import Card
        from radar.reader import front
        from tests.test_archive import NOW

        with using("es"):
            d = study(SPLIT)
            card = Card("x", d, False, False, 0, False, NOW, "test")
            output = front([card], [edition_brief(d)], "RADAR", width=54)
            self.assertIn("27%", output)

    def test_simulator_is_named_when_the_passage_identifies_it(self):
        with using("es"):
            self.assertIn("simulador", edition_brief(study(LOSS))["title"].lower())

    def test_projection_is_not_a_measured_result(self):
        from radar.results import measured_result

        for prefix in (
            "We hypothesize that ",
            "Our forecast suggests that ",
            "The team predicts that ",
        ):
            self.assertIsNone(measured_result(study(prefix + TIME)))
