import unittest

from radar.castellano import brief
from tests.test_plain import decision


class Scoped(unittest.TestCase):
    def test_scopes(self):
        q = "On suite A, our method reduces total cost by 17%; on suite B, it cuts total cost by 8%."
        b = brief(decision(q))
        self.assertIn("17%", b["summary"])
        self.assertIn("8%", b["summary"])
        self.assertIn(q, b["evidence"])

    def test_units(self):
        q = "Our system reduces per-query token usage by up to 28% compared with the baseline."
        b = brief(decision(q))
        self.assertIn("hasta", b["summary"])
        self.assertIn("fragmentos", b["context"])
        self.assertIn("consulta", b["summary"])

    def test_abstain(self):
        from radar.scoped import extract

        for phrase in ("may reduce", "does not reduce", "reduces estimated", "could reduce"):
            self.assertIsNone(extract(f"It {phrase} memory usage by 19% compared with default."))
        for amount in ("120%", "0%", "2% and 7%", "20% to 40%", "12% in theory"):
            self.assertIsNone(
                extract(f"It reduces memory usage by {amount} compared with default.")
            )

    def test_pair(self):
        from radar.scoped import extract

        q = "The method reduces peak memory by up to 51% against A and 13% against B."
        a, b = extract(q)
        self.assertEqual((a.reference, b.reference), ("A", "B"))
        self.assertEqual((a.value, b.value), ("51", "13"))
        self.assertEqual(a.quote, q)

    def test_attempt(self):
        q = r"On a programming benchmark, the method raises Pass@1 from 12\% to 35\%."
        b = brief(decision(q))
        self.assertIn("primer intento", b["summary"])
        self.assertIn(q, b["evidence"])
        self.assertNotIn("Pass@", b["summary"])

    def test_ambiguous(self):
        from radar.scoped import extract

        for q in (
            "Prior work reduces total cost by 30% relative to A.",
            "Compared with A, it reduces total cost by 15% and 17%.",
            "It reduces total cost by more than 100% against A.",
            "It reduces total cost by 10% against A and up to 21% against A.",
        ):
            self.assertIsNone(extract(q))

    def test_non_numeric_tail(self):
        q = "On A, it cuts total cost by 8%; on B, it cuts total cost by 6% relative to C, and the savings persist elsewhere."
        self.assertIn("6%", brief(decision(q))["summary"])

    def test_resources(self):
        line = "Compared with an earlier model, it achieves around 20% lower latency and 13% lower peak memory on average."
        b = brief(decision(line))
        self.assertIn("20%", b["summary"])
        self.assertIn("13%", b["summary"])
        self.assertIn("promedio", b["summary"])
        self.assertIn("memoria", b["summary"])

    def test_order(self):
        line = "Compared with the old system, it cuts cost by 25% and 12% on training and test datasets, respectively."
        b = brief(decision(line))
        self.assertIn("25%", b["summary"])
        self.assertIn("12%", b["summary"])
        self.assertIn("entrenamiento", b["summary"])
        self.assertIn("prueba", b["summary"])

    def test_mixed_rejection(self):
        from radar.scoped import paired

        for line in (
            "It achieves 20% lower latency and 30% higher memory usage.",
            "Compared to A, it achieves 20% lower latency and 130% lower memory usage.",
            "Compared to A, it achieves 20% lower latency and 30% lower memory usage but loses accuracy.",
        ):
            self.assertIsNone(paired(line))
