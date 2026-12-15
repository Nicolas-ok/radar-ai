import unittest
from dataclasses import replace

from radar.archive import Archive
from radar.editorial import decide
from radar.reader import front
from tests.test_archive import NOW, dataset, ready_dataset


class Newsroom(unittest.TestCase):
    def setUp(self):
        self.paper = replace(
            dataset()[4],
            title="Low-power neural inference",
            text="A neural network was evaluated for speech recognition on mobile devices. Energy consumption dropped from 24 to 6 joules compared with the previous model at matched accuracy.",
        )
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)

    def test_priority_physical_vs_dataset(self):
        lab = replace(
            self.paper,
            work_id="study:sample",
            url="https://sample.invalid",
            id="lab",
            title="Composite materials",
            text="We fabricated 17 samples of a new composite. We evaluated a neural network for material design. Compared with the standard material, manufacturing cost dropped from 42 to 15 dollars.",
        )
        screen = replace(
            self.paper,
            text="We evaluated a neural classifier on real-world datasets for clinical prediction. Compared with the baseline, accuracy increased from 50% to 76% at matched latency. We release code and datasets.",
        )
        ordered = decide([screen, lab], NOW)
        self.assertEqual([d.status for d in ordered], ["eligible", "eligible"])
        self.assertEqual(ordered[0].primary, lab)

    def test_quantified_spanish(self):
        from radar.castellano import brief

        (d,) = decide([self.paper], NOW)
        s = brief(d)
        self.assertIn("energía", str(s["summary"]).lower())
        self.assertIn("24 a 6 julios", s["summary"])
        self.assertTrue(all(x in self.paper.text or x in self.paper.title for x in s["evidence"]))

    def test_unknown_metric(self):
        from radar.castellano import brief

        p = replace(
            self.paper,
            text="We evaluated a neural classifier on a dataset with 870 observations. It reports 33% overall improvement compared with a prior method for image recognition.",
        )
        (d,) = decide([p], NOW)
        self.assertNotIn("870%", brief(d)["summary"])
        self.assertNotIn("33% de precisión", brief(d)["summary"])

    def test_compact(self):
        self.db.ingest(ready_dataset(), NOW)
        cards = self.db.listing("today", NOW)[:5]
        s = {
            "title": "Un método para reconocer la voz",
            "summary": "El consumo de energía bajó a la mitad. La comparación se hizo con seis equipos de la generación anterior.",
        }
        view = front(cards, [s] * 5, "RADAR", 79, 0)
        self.assertNotIn("…", view)
        self.assertLessEqual(len(view.splitlines()), 24)

    def test_tradeoff_and_group_size(self):
        from radar.castellano import brief

        (base,) = decide([self.paper], NOW)
        for text, expected in [
            (
                "The parts retained 72–84% of their original strength at 18–31% lower cost.",
                "18–31%",
            ),
            (
                "In the simulation, 4 of 10 robots completed the task without human intervention.",
                "4 de 10",
            ),
            ("The baseline raised the score from 2.8 to 4.1 on the new dataset.", "2,8 a 4,1"),
            ("In this trial the error rate fell from 9% to 3%.", "9% a 3%"),
            ("Tests showed an overall improvement of 20% over previous approaches.", "20%"),
        ]:
            d = replace(base, primary=replace(base.primary, text=text), passage=text)
            s = brief(d)
            self.assertIn(expected, s["title"] + " " + s["summary"])

    def test_no_projection_as_observation(self):
        from radar.castellano import brief

        (base,) = decide([self.paper], NOW)
        t = "The model could reduce training time by 45%."
        d = replace(base, primary=replace(base.primary, text=t), passage=t)
        self.assertNotIn("45%", brief(d)["summary"])

    def test_decimal_and_negative_condition(self):
        from radar.castellano import _outcome

        text = "The score rose from 2.1 to 3.4 (of 7) and adding attention took it to 5.63, halving errors."
        self.assertIn("5,63", _outcome(text)[1])
        group = "In a game, 6 of 9 agents reached the goal with no communication channel."
        self.assertIn("sin canal", _outcome(group)[1])

    def test_measured_frequency(self):
        base = "We tested neural agents on a planning task. Compared with the previous model, errors decreased from 25% to 9%. "
        specific = replace(self.paper, text=base + "In the trial, 9 of 12 agents reached the goal.")
        vague = replace(self.paper, text=base + "In the trial, several agents reached the goal.")
        self.assertGreater(decide([specific], NOW)[0].score, decide([vague], NOW)[0].score)

    def test_comparison_context(self):
        from radar.castellano import _metric, _outcome

        self.assertIn(
            "3,2%",
            _outcome(
                "Mean MAE and RMSE reductions of 3.2% and 5.1% relative to the best single expert."
            )[1],
        )
        self.assertIn(
            "12 a 28",
            _outcome("This model improves from 12 to 28 hits, while other models show declines.")[
                1
            ],
        )
        self.assertIn("14%", _metric("Success rises from 3 % to 14 % on unseen routes."))

    def test_unseen_routes_and_repeats(self):
        from radar.castellano import _metric

        text = "On roads the vehicle never drove, success rose from 12% to 46%, and to 42% in a repeat pass, with no crashes."
        self.assertIn("42%", _metric(text))
        self.assertIsNone(_metric("Success did not rise from 12% to 46%."))

    def test_reorder_once_when_upgrading(self):
        self.db.ingest(ready_dataset(), NOW)
        expected = [c.key for c in self.db.listing("today", NOW, True)]
        self.db.action(expected[0], "save")
        self.db.conn.execute("UPDATE decisions SET rule='old'")
        self.db.conn.execute("UPDATE slots SET work=? WHERE slot=1", (expected[1],))
        self.db.conn.execute("UPDATE slots SET work=? WHERE slot=2", (expected[0],))
        self.db.ingest([], NOW)
        self.assertEqual([c.key for c in self.db.listing("today", NOW)], expected)
        self.assertEqual(self.db.listing("saved", NOW)[0].key, expected[0])

    def test_source_first(self):
        from radar.reader import detail

        self.db.ingest([self.paper], NOW)
        (card,) = self.db.listing("today", NOW)
        self.assertTrue(any(self.paper.url in line for line in detail(card, None, True)[:4]))


class ApplicationBriefs(unittest.TestCase):
    def test_supported_measurements_only(self):
        from radar.castellano import brief

        d = decide([dataset()[0]], NOW)[0]
        for title, sentence, expected in (
            (
                "Image-to-SVG generation",
                "A metric improves Spearman correlation with human ratings from 0.32 to 0.67.",
                "0,32 a 0,67",
            ),
            (
                "Crowd density forecasting",
                "A network is reducing the average Jensen-Shannon divergence by approximately 14% compared with earlier work.",
                "14%",
            ),
            (
                "Instruction data",
                "The set achieves a domain comprehensiveness score of 80%, compared with 63% for direct generation.",
                "63%",
            ),
        ):

            def render(text, title=title):
                return brief(
                    replace(
                        d,
                        primary=replace(d.primary, title=title, text=text),
                        passage=text,
                        score=14,
                    )
                )

            card = render(sentence)
            self.assertIn(expected, card.get("measure", "") + " " + card["summary"])
            unverified = render("We could not confirm that " + sentence)
            self.assertNotIn(expected, unverified.get("measure", "") + " " + unverified["summary"])
            self.assertIn(sentence, render(sentence)["evidence"])


class PlainLanguage(unittest.TestCase):
    def render(self, title, text):
        from radar.castellano import brief

        d = decide([dataset()[0]], NOW)[0]
        return brief(
            replace(d, score=16, primary=replace(d.primary, title=title, text=text), passage=text)
        )

    def test_scores_are_not_accuracy(self):
        for title, text, technical in [
            (
                "Detecting AI-generated videos",
                "Our detector achieves an average AUC of 78.3% on this task.",
                "78,3%",
            ),
            (
                "Named entity recognition",
                "Fine-tuned encoders achieve a strict entity F1 of 82% while a generative model peaks at 71%.",
                "82%",
            ),
            ("Image to SVG", "Spearman correlation with human ratings from 0.23 to 0.60.", "0,60"),
        ]:
            card = self.render(title, text)
            plain = " ".join(
                card.get(k, "")
                for k in ("short", "fact", "title", "summary", "context", "use", "limit")
            )
            self.assertNotRegex(plain, r"(?i)\b(AUC|F1|Spearman|correlación)\b")
            self.assertNotIn(technical, plain)
            self.assertIn(technical, card["measure"])
            self.assertIn(text, card["evidence"])
            self.assertTrue(card["use"] and card["limit"])

    def test_reverse_score_and_unverified_mechanism(self):
        card = self.render(
            "Named entity recognition",
            "Fine-tuned encoders achieve a strict entity F1 of 61% while a generative model peaks at 83%.",
        )
        self.assertNotIn("superó", card["summary"])
        card = self.render(
            "Detecting AI-generated videos", "Our detector achieves an average AUC of 82%."
        )
        self.assertNotIn("movimiento", card["summary"])

    def test_jargon_stays_in_evidence(self):
        from radar.language import readable

        self.assertTrue(
            readable(
                {
                    "title": "Ordenar fotos",
                    "summary": "La IA distinguió los grupos.",
                    "evidence": ["AUC 0.8"],
                }
            )
        )
        for term in ("F1", "AUC", "ROC-AUC", "RMSE", "Spearman"):
            self.assertFalse(readable({"title": "Medición", "summary": "El resultado fue " + term}))

    def test_reading_and_source_views(self):
        from types import SimpleNamespace

        from radar.reader import detail

        text = "The detector achieves an average AUC of 83%."
        b = self.render("Detecting AI-generated videos", text)
        d = decide([dataset()[0]], NOW)[0]
        card = SimpleNamespace(decision=d, key="example", changed=False, reviewed=False)
        body = " ".join(detail(card, b))
        self.assertTrue(
            all(
                x in body
                for x in (
                    "Qué encontraron",
                    "Por qué importa",
                    "Para qué podría servir",
                    "Hasta dónde llega la prueba",
                )
            )
        )
        self.assertNotIn("AUC", body)
        self.assertIn("AUC media del 83%", " ".join(detail(card, b, True)))
