import unittest
from dataclasses import replace

from radar.conditions import conditions
from radar.discovery import lead
from tests.test_code_release import PAPER


class Correction(unittest.TestCase):
    def test_result(self):
        result = "En pruebas físicas, la tasa de éxito llegó al 67% en el circuito rural."
        item = replace(
            PAPER,
            title="Robots de transporte en el circuito rural",
            text="Los robots de transporte en el circuito rural son el futuro de esta comarca. "
            + result,
        )
        self.assertEqual(lead(item), result)
        self.assertIn("67%", conditions(item)[1])

    def test_adaptation(self):
        item = replace(
            PAPER,
            title="Robot testing",
            text="We adapt the policy using teleoperated demonstrations. The robot completed the trial in simulation.",
        )
        self.assertIn("simulation", conditions(item)[1])

    def test_typesetting(self):
        from radar.conditions import typography

        self.assertEqual(typography(r"R\'ios \gamma"), typography("Ríos γ"))
        self.assertNotEqual(typography("−8 ms"), typography("8 s"))

    def test_excerpt(self):
        from radar.conditions import research_quote
        from tests.test_plain import decision

        line = "A calibration step raised accuracy from 35% to 59% across seven unseen test sites."
        d = decision(line)
        d = replace(d, status="eligible", primary=replace(PAPER, text=line), passage=line)
        self.assertEqual(research_quote(d)["summary"], line)
        self.assertIsNone(research_quote(replace(d, status="follow")))
        self.assertIsNone(research_quote(replace(d, passage=line[:-2])))

    def test_combining_accents(self):
        from radar.conditions import typography

        self.assertEqual(typography(r"Fa\c{c}\u{a}"), "Façă")

    def test_relative_comparison(self):
        from radar.conditions import research_quote
        from tests.test_plain import decision

        line = "Across three regions, the index reduced query latency by 27% compared with a linear scan."
        for text, expected in [
            (line, True),
            (line.replace("reduced", "could reduce"), False),
            (line.replace("compared with a linear scan", "in trials"), False),
        ]:
            d = replace(
                decision(text), status="eligible", primary=replace(PAPER, text=text), passage=text
            )
            self.assertEqual(bool(research_quote(d)), expected)

    def test_generic_template_can_use_attributed_excerpt(self):
        from unittest.mock import patch

        from radar.castellano import edition_brief
        from radar.i18n import using
        from tests.test_plain import decision

        line = "Across three regions, the index reduced query latency by 27% compared with a linear scan."
        d = replace(
            decision(line), status="eligible", primary=replace(PAPER, text=line), passage=line
        )
        with (
            using("es"),
            patch("radar.castellano.brief", return_value={"family": "time", "use": "query"}),
        ):
            self.assertEqual(edition_brief(d)["summary"], line)
