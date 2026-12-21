import unittest
from dataclasses import replace

from radar.castellano import edition_brief, publishable
from radar.feeds import _parse
from radar.i18n import using
from radar.results import measured_result
from tests.test_scoped_results import study

PAIR = (
    "The routing policy cuts model calls by 18.5% on Valley-3 and 39% on Bridge-X, "
    "with success rate decreases of 0.8 and 7.23 percentage points, respectively."
)
SINGLE = "On River-2, the policy reduces latency by 31% while lowering accuracy by 2.4 percentage points."
ABS = "The agent solves 52% of tasks on PathBench, outperforming the baseline by 8.5%."
SIM = (
    "Compared with a high-resolution reference, simulation runtime decreases by 21%, "
    "with a 0.35% final volume difference."
)


class Tradeoffs(unittest.TestCase):
    def test_preserve_numbers_and_conditions(self):
        for sentence, words in [
            (PAIR, ["Valley-3", "18,5%", "0,8 puntos", "Bridge-X", "39%", "7,23 puntos"]),
            (SINGLE, ["River-2", "31%", "2,4 puntos"]),
            (ABS, ["52%", "PathBench", "8,5%"]),
            (ABS.replace("8.5%", "8.5 percentage points"), ["8,5 puntos"]),
            (SIM, ["21%", "0,35%", "volumen"]),
        ]:
            with self.subTest(sentence=sentence):
                d = study(sentence)
                self.assertTrue(publishable(d))
                for lang in ("es", "en"):
                    with using(lang):
                        s = edition_brief(d)
                        self.assertIn(sentence, s["evidence"])
                        self.assertTrue(s["limit"])
                        if lang == "es":
                            for word in words:
                                self.assertIn(word, s["summary"])

    def test_no_guessing(self):
        for line in [
            PAIR.replace(", respectively", ""),
            PAIR.replace("Bridge-X", "Valley-3"),
            PAIR.replace("0.8", "105"),
            PAIR.replace("decreases", "increases"),
            "Prior work reported that " + SINGLE,
            ABS.replace("8.5%", "8.5"),
            ABS.replace("solves", "may solve"),
            SIM.replace("difference", "improvement"),
        ]:
            self.assertIsNone(measured_result(study(line)), line)
        self.assertIsNone(measured_result(replace(study(PAIR), passage=PAIR[:-12])))

    def test_date_conflict(self):
        def entry(code, date):
            return f'<entry><title>Tests</title><link href="https://arxiv.org/abs/{code}.34567v1"/><published>{date}T12:00:00Z</published><summary>Example</summary></entry>'

        body = (
            "<feed>"
            + entry("2601", "2026-03-15")
            + entry("2605", "2026-04-17")
            + entry("2603", "2026-03-01")
            + "</feed>"
        ).encode()
        batch = _parse("arxiv", body)
        self.assertEqual(len(batch.items), 1)
        self.assertEqual(batch.items[0].work_id, "arxiv:2603.34567")
        self.assertTrue(any("fecha" in w for w in batch.warnings))

    def test_absolute_rates_are_not_relative(self):
        line = "On Track-B, the new encoder improved recall from 37.8% to 52.1%."
        with using("es"):
            s = measured_result(study(line))
            self.assertIn("37,8%", s["summary"])
            self.assertIn("52,1%", s["summary"])
            self.assertIn("Track-B", s["summary"])
            self.assertNotIn("14,3%", s["summary"])
            self.assertIsNone(measured_result(study(line.replace("improved", "reduced"))))
            self.assertIsNone(measured_result(study(line + " However, latency doubled.")))

    def test_boundary_and_revision_dates(self):
        from datetime import UTC, datetime

        from radar.feeds import date_conflict
        from tests.test_code_release import PAPER

        item = replace(
            PAPER,
            work_id="arxiv:2512.99999",
            version="v1",
            published_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
        self.assertFalse(date_conflict(item))
        self.assertFalse(
            date_conflict(
                replace(item, version="v2", published_at=datetime(2026, 6, 1, tzinfo=UTC))
            )
        )

    def test_independent_measurement_clauses(self):
        for line in (
            "Across four warehouse tasks, the planner reduced runtime by 32% over the strongest baseline while maintaining accuracy.",
            "The compact encoder achieves a recall of 78%, a 15% relative improvement over the best baseline on five test sets.",
            "In simulated trials, the control model reduces compute cost by 31% versus the baseline but loses 3 percentage points of accuracy.",
        ):
            from radar.conditions import research_quote

            with self.subTest(line=line):
                self.assertEqual(research_quote(study(line))["summary"], line)
                self.assertIsNone(research_quote(study("A previous study reported: " + line)))
                self.assertIsNone(research_quote(study(line.replace("baseline", "target"))))
                self.assertIsNone(
                    research_quote(study(line + " However, results were not significant."))
                )

    def test_measured_before_after(self):
        line = "This training improves ParkSet accuracy by 11.5 percentage points, from 31.5% to 43%, across three splits."
        with using("es"):
            story = measured_result(study(line))
            self.assertIn("ParkSet", story["summary"])
            self.assertIn("11,5 puntos porcentuales", story["summary"])
            self.assertIsNone(measured_result(study(line.replace("11.5", "12.5"))))
