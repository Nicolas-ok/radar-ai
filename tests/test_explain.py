import textwrap
import unittest
from dataclasses import replace

from radar.castellano import brief
from radar.editorial import decide
from tests.test_archive import NOW, dataset


class Explanation(unittest.TestCase):
    def explain(self, title, context, result):
        (base,) = decide([dataset()[4]], NOW)
        p = replace(base.primary, title=title, text=context + " " + result)
        d = replace(base, primary=p, passage=result)
        s = brief(d)
        self.assertTrue(all(e in p.text or e in title for e in s["evidence"]))
        self.assertLessEqual(len(textwrap.wrap(s["summary"], 75)), 2)
        self.assertLessEqual(len(s["title"]), 73)
        return s

    def test_procedures(self):
        s = self.explain(
            "Learning in data agents",
            "We tested agents on 310 queries.",
            "Reusing procedures reduced tool calls by 28% and cost by 16% on the benchmark.",
        )
        self.assertIn("16%", s["title"] + s["summary"])
        self.assertIn("28%", s["summary"])
        self.assertIn("310", s["context"])

    def test_prices(self):
        s = self.explain(
            "Artificial agents",
            "In an experiment with language models.",
            "In a pricing game, 6 of 10 models formed a cartel with no communication channel.",
        )
        self.assertIn("precios", s["title"] + s["summary"])
        self.assertIn("6 de 10", s["summary"])
        self.assertIn("empresas", s["context"])

    def test_evidence_errors(self):
        s = self.explain(
            "Evidence retrieval",
            "Closed-book answers contain a factual error in 54% of cases.",
            "Adding a graph raises the score from 3 to 6, reducing the error rate to 23%.",
        )
        self.assertIn("54%", s["summary"])
        self.assertIn("23%", s["summary"])

    def test_unsupported(self):
        s = self.explain(
            "AI for markets",
            "The research is preliminary.",
            "In a pricing game, 6 of 10 models could form a cartel.",
        )
        self.assertNotIn("6 de 10", s["summary"])
