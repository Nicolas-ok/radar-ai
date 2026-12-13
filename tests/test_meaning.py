from dataclasses import replace
from unittest import TestCase

from radar.castellano import brief
from tests.test_plain import decision


def render(title, intro, result):
    d = decision(result)
    return brief(replace(d, primary=replace(d.primary, title=title, text=intro + " " + result)))


class Meaning(TestCase):
    def test_evidence_links(self):
        purpose = "We identify which model generated a given text."
        result = "On held-out samples the model achieved 83% accuracy."
        s = render("Identifying the source of a text", purpose, result)
        self.assertIn("modelo", s["title"])
        self.assertIn("texto", s["summary"])
        self.assertIn("83%", s["summary"])
        self.assertIn(purpose, s["evidence"])
        self.assertIn(result, s["evidence"])
        self.assertIn("texto", s["simple"])

    def test_scope(self):
        s = render(
            "Model authorship attribution",
            "We identify the source model of a text.",
            "When both the domain and model version change, the classifier reaches 71% accuracy.",
        )
        self.assertIn("versión", s["summary"] + s["limit"])
        self.assertNotIn("plagio", str(s))

    def test_not_background(self):
        result = "Our model achieved 78% accuracy."
        for intro in [
            "Prior work on speech recognition motivated us.",
            "We do not study speech recognition.",
            "A future application is speech recognition.",
        ]:
            s = render("Evaluating a classifier", intro, result)
            self.assertNotIn("voz", s["title"])
            self.assertNotIn("task", s)

    def test_ambiguous(self):
        s = render(
            "Speech recognition and machine translation",
            "We compare two tasks.",
            "Our model reached 66% accuracy.",
        )
        self.assertNotIn("task", s)

    def test_operational_metric(self):
        s = render(
            "Machine translation",
            "We translate documents.",
            "The method reduced runtime by 45% compared with the baseline.",
        )
        self.assertIn("traduc", s["title"].lower())
        self.assertIn("45%", s["summary"])
        self.assertNotIn("acert", s["summary"])
        self.assertNotIn("calidad mejoró", s["summary"])

    def test_no_rehabilitation(self):
        s = render("Speech recognition", "We transcribe audio.", "We might achieve 99% accuracy.")
        self.assertNotIn("task", s)
        self.assertNotIn("99%", s["summary"])

    def test_scope_survives_rewrite(self):
        story = render(
            "Speech recognition",
            "We transcribe audio.",
            "In a simulation, the model achieved 81% accuracy.",
        )
        self.assertIn("simulación", story["limit"])

    def test_contradiction(self):
        s = render(
            "Machine translation",
            "We do not evaluate machine translation.",
            "The system achieved 51% accuracy.",
        )
        self.assertNotIn("task", s)

    def test_competing_metric(self):
        s = render(
            "Machine translation",
            "We translate texts.",
            "The auxiliary classifier achieved 69% accuracy.",
        )
        self.assertNotIn("task", s)

    def test_question_not_finding(self):
        from radar.castellano import publishable

        d = decision("The method improved a composite score by 18% compared to prior work.")
        d = replace(d, primary=replace(d.primary, title="Reliable automated program repair"))
        s = brief(d)
        self.assertTrue(s.get("purpose_only"))
        self.assertNotIn("18%", s["summary"])
        self.assertNotIn("use", s)
        self.assertFalse(publishable(d))
        self.assertIn("corregir", s["summary"])
        self.assertFalse(brief(replace(d, status="follow", score=0)).get("purpose_only"))

    def test_compression_not_speed(self):
        s = render(
            "Model compression for mobile devices",
            "We evaluate model compression.",
            "We report a 44% improvement on a composite benchmark.",
        )
        self.assertTrue(s.get("purpose_only"))
        self.assertNotIn("rápido", s["summary"])

    def test_generic_no_claim(self):
        s = render(
            "Learning new strategies",
            "Earlier studies tested image generation.",
            "A composite measure improved by 44%.",
        )
        self.assertNotIn("purpose_only", s)
