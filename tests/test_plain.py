from dataclasses import replace
from unittest import TestCase

from radar.archive import Archive
from radar.castellano import brief
from radar.editorial import decide
from tests.test_archive import NOW, dataset


def decision(text):
    d = decide([dataset()[4]], NOW)[0]
    return replace(
        d,
        primary=replace(d.primary, title="An experiment with a new system", text=text),
        passage=text,
    )


class Plain(TestCase):
    def test_comparison(self):
        d = decision(
            "In simulations, task success rate increased from 42% to 71% compared with the baseline."
        )
        s = brief(d)
        self.assertIn("tareas", s["summary"])
        self.assertIn("simul", s["limit"])
        self.assertIn(d.passage, s["evidence"])
        self.assertIn("71%", s["summary"])
        self.assertTrue(s["use"])

    def test_maximum(self):
        s = brief(
            decision(
                "The system increases processing throughput by up to 3.2x compared with the baseline."
            )
        )
        self.assertIn("hasta 3,2", s["summary"])
        self.assertIn("promedio", s["limit"])

    def test_projections_and_invalid(self):
        for start in [
            "It might increase",
            "It did not increase",
            "We aim to raise",
            "It could increase",
        ]:
            self.assertNotIn(
                "94%", brief(decision(start + " accuracy from 51% to 94%."))["summary"]
            )
        for text in [
            "Accuracy increased from 34% to 112%.",
            "Latency fell from 45 ms to 4 seconds.",
            "Accuracy rose from 90% to 60%.",
        ]:
            self.assertNotIn("use", brief(decision(text)))

    def test_learning(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        d = decision("The model reduced training time by 25% compared with the baseline.")
        other = decision("The algorithm reduced training time by 13% compared with the baseline.")
        before = db.reading(other)
        self.assertTrue(db.toggle_clarity("example", d))
        self.assertNotEqual(before["summary"], db.reading(other)["summary"])
        self.assertIn("13%", db.reading(other)["summary"])
        self.assertFalse(db.toggle_clarity("example", d))
        self.assertEqual(before, db.reading(other))

    def test_context_and_conflicts(self):
        d = decision("In speech recognition, accuracy increased from 41% to 71%.")
        self.assertIn("voz", brief(d)["title"].lower())
        for text in (
            "Accuracy increased from 75% to 45%.",
            "Accuracy increased from 32% to 114%.",
            "If accuracy increased from 5% to 94%, costs would fall.",
        ):
            self.assertTrue(brief(decision(text)).get("uncertain"))
        d = decision(
            "In a benchmark, our system increases image processing throughput by up to 2x."
        )
        self.assertIn("hasta 2 veces", brief(d)["summary"])

    def test_clearance_does_not_change_interest(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(dataset(), NOW)
        cards = db.listing("today", NOW)
        card = next(
            c for c in cards if "memory" in c.decision.passage and "GB" in c.decision.passage
        )
        db.action(card.key, "useful")
        before = db.listing("today", NOW)
        db.toggle_clarity(card.key, card.decision)
        self.assertEqual(before, db.listing("today", NOW))
        self.assertEqual(db.get(card.key).vote, 1)

    def test_unclear_comparison_stays_in_archive(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        p = replace(
            dataset()[4],
            title="A new model for image tagging",
            text="We evaluated a neural classifier on 800 samples. Compared with the baseline, our system achieves a 35% improvement in the benchmark score. We release the code and data.",
        )
        db.ingest([p], NOW)
        self.assertEqual(len(db.listing("week", NOW)), 1)
        self.assertFalse(db.listing("today", NOW))
        from radar.explore import with_week

        self.assertFalse(with_week(db, NOW, [])[0])

    def test_parallel_comparisons(self):
        s = brief(
            decision("A model achieved an accuracy of 88% versus 69% for the earlier system.")
        )
        self.assertIn("88%", s["summary"])
        self.assertIn("69%", s["summary"])
        self.assertNotIn("Antes", s["summary"])
        self.assertFalse(brief(decision("It reached an accuracy of 74% versus 169%.")).get("use"))

    def test_qualifiers(self):
        for line, fact in [
            ("A robot raised success on a sorting task from 31% to 79%.", "79%"),
            ("We improved accuracy by 16 percentage points.", "16 puntos porcentuales"),
            ("On new samples the algorithm reduced error by 23% over the previous best.", "23%"),
            ("The mean error was 18% to 27% lower than that of the baseline.", "18% y un 27%"),
        ]:
            s = brief(decision(line))
            self.assertIn(fact, s["summary"])
            self.assertIn(line, s["evidence"])
            self.assertIn("limit", s)
        for s in (
            "The attack success rate rose from 5% to 32%.",
            "We aim to reduce error by 23%.",
            "The success rate fell from 14% to 30%.",
        ):
            self.assertFalse(brief(decision(s)).get("use"))

    def test_same_metric_retains_scope(self):
        for sentence in (
            "In internal tests, the controller increased accuracy from 14% to 31%.",
            "In a simulation, accuracy rose from 45% to 50%.",
        ):
            result = brief(decision(sentence))
            self.assertTrue("internas" in result["limit"] or "simulación" in result["limit"])
            self.assertLessEqual(len(result["title"]), 72)

    def test_rate_is_not_points(self):
        d = decision("The system reduced the error rate by 17% relative to the baseline.")
        s = brief(d)
        self.assertIn("17%", s["summary"])
        self.assertNotIn("17 puntos", s["summary"])
        self.assertIn("proporción inicial", s["context"])

    def test_disallow_unsupported_cut(self):
        s = brief(decision("The model reduced cost by 10% to 30% compared with an earlier system."))
        self.assertTrue(s.get("uncertain"))
