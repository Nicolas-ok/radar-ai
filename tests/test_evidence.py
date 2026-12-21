import json
import unittest
from contextlib import closing
from dataclasses import replace

from radar.archive import Archive
from radar.castellano import _metric, edition_brief
from radar.editorial import decide
from radar.exports import render
from radar.i18n import using
from radar.reader import detail, reading_text
from tests.test_archive import NOW, ready_dataset
from tests.test_scoped_results import study

RANGE = "In field trials, the robot achieved success rates ranging from 62.7% to 81.6%, while requiring 2.3 seconds more per task."
CHANGE = "The success rate increased from 62.7% to 81.6%."
MULTI = (
    "We tested a neural classifier on 920 examples. Accuracy increased from 41% to 83% compared with the baseline. "
    "In a separate experiment on 430 examples, the neural classifier reduced latency from 82 ms to 35 ms compared with the baseline."
)


class Evidence(unittest.TestCase):
    def test_interval_not_progression(self):
        for lang in ("es", "en"):
            with self.subTest(lang=lang), using(lang):
                d = study(RANGE)
                story = edition_brief(d)
                self.assertNotEqual(_metric(RANGE), _metric(CHANGE))
                self.assertNotIn("pasó de" if lang == "es" else "went from", reading_text(story))
                self.assertIn("62,7%" if lang == "es" else "62.7%", reading_text(story))
                self.assertIn(RANGE, story["evidence"])
                self.assertTrue(story.get("keep_scope"))
                with closing(Archive(":memory:")) as db:
                    db.ingest(ready_dataset(), NOW)
                    card = replace(db.listing("week", NOW)[0], decision=d)
                    self.assertIn(RANGE, " ".join(detail(card, story, True)))
                    exported = json.loads(
                        render([card], [story], "week", False, set(), "json", False)
                    )
                    self.assertEqual(exported["stories"][0]["summary"], reading_text(story))

    def test_distinct_claims_and_provenance(self):
        from radar.evidence import claims, supported

        d = study(MULTI)
        facts = claims(d)
        self.assertEqual(
            [(f.metric, f.values, f.unit) for f in facts],
            [("accuracy", ("41", "83"), "%"), ("latency", ("82", "35"), "ms")],
        )
        for f in facts:
            self.assertEqual(f.quote, d.primary.text[f.start : f.end])
            self.assertTrue(supported(f, d.primary))
            self.assertFalse(supported(replace(f, values=("41", "90")), d.primary))
            self.assertFalse(supported(replace(f, unit="seconds"), d.primary))
            self.assertFalse(supported(replace(f, metric="recall"), d.primary))
            self.assertFalse(supported(f, replace(d.primary, version="v9")))
        self.assertFalse(supported(replace(facts[0], relation="range"), d.primary))
        self.assertEqual(claims(study(RANGE))[0].relation, "range")

    def test_independent_results_survive_cache(self):
        item = replace(ready_dataset()[0], text=MULTI)
        d = decide([item], NOW)[0]
        self.assertGreaterEqual(len(d.windows), 2)
        with closing(Archive(":memory:")) as db:
            db.ingest([item], NOW)
            card = db.listing("week", NOW)[0]
            db.action(card.key, "save")
            db.conn.execute(
                "UPDATE decisions SET rule='legacy',detail=json_remove(detail,'$.windows')"
            )
            self.assertFalse(db.get(card.key).decision.windows)
            db.ingest([], NOW)
            restored = db.get(card.key)
            self.assertTrue(restored.saved)
            self.assertEqual(restored.decision.windows, d.windows)
            self.assertEqual(db.conn.execute("SELECT count(*) FROM decisions").fetchone()[0], 2)

    def test_reject_invalid_or_speculative_claims(self):
        from radar.evidence import claims

        for line in (
            "Latency fell from 9 ms to 3 seconds.",
            "Accuracy fell from 42% to 82%.",
            "Accuracy could increase from 32% to 85%.",
            "Accuracy ranged from 44% to 110%.",
            "Accuracy did not improve from 14% to 30%.",
        ):
            self.assertFalse(claims(study(line)), line)

    def test_check_every_measurement_in_a_sentence(self):
        from radar.evidence import grounded

        d = study(MULTI)
        quotes = MULTI.split(". ")
        story = {
            "title": "Results",
            "summary": "Accuracy increased from 41% to 83%. Latency fell from 82 ms to 35 ms.",
            "evidence": [d.primary.title, *quotes],
        }
        self.assertTrue(grounded(d, story))
        for summary in (
            "Accuracy increased from 41% to 86%.",
            "Accuracy increased from 83% to 41%.",
            "Latency fell from 82 ms to 35 seconds.",
            "The gain was 41 percentage points.",
            "Accuracy increased from 41% to 83%. An extra test achieved 98%.",
        ):
            self.assertFalse(grounded(d, dict(story, summary=summary)), summary)
        self.assertFalse(grounded(d, dict(story, evidence=[d.primary.title, quotes[1]])))
        self.assertFalse(
            grounded(
                study(RANGE),
                dict(story, summary="Success rate went from 62.7% to 81.6%.", evidence=[RANGE]),
            )
        )

    def test_ranges_remain_distinct_from_changes_in_each_view(self):
        from radar.reader import front

        for text in (
            "Success rates varied from 42% to 76% over six routes.",
            "Success rates ranged between 42% and 76% over six routes.",
        ):
            d = study(text)
            s = edition_brief(d)
            self.assertNotIn("pasó de", reading_text(s))
            self.assertIn("42%", reading_text(s))
            with closing(Archive(":memory:")) as db:
                db.ingest(ready_dataset(), NOW)
                c = replace(db.listing("week", NOW)[0], decision=d)
                self.assertNotIn("pasó de", front([c], [s], "RADAR"))
                self.assertIn(text, " ".join(detail(c, s, True)))

    def test_show_all_independent_results_with_their_own_sources(self):
        with closing(Archive(":memory:")) as db:
            db.ingest([replace(ready_dataset()[0], text=MULTI)], NOW)
            c = db.listing("week", NOW)[0]
            story = edition_brief(c.decision)
            passages = story["evidence"][1:]
            for w in c.decision.windows:
                self.assertIn(MULTI[w.start : w.end], passages)
            self.assertEqual(len(passages), len(set(passages)))

    def test_wrong_metric_or_qualifier_is_not_supported(self):
        from radar.evidence import grounded

        d = study(CHANGE)
        self.assertFalse(
            grounded(d, dict(summary="Precision increased from 62.7% to 81.6%.", evidence=[CHANGE]))
        )
        self.assertFalse(
            grounded(
                d,
                dict(summary="The success rate decreased from 62.7% to 81.6%.", evidence=[CHANGE]),
            )
        )
        line = "On held-out tasks, runtime fell by up to 34% compared with the baseline."
        self.assertFalse(
            grounded(study(line), dict(summary="Runtime fell by 34% on average.", evidence=[line]))
        )

    def test_level_relative_change_and_points_are_distinct(self):
        from radar.evidence import claims, supported

        text = (
            "On Valley, the planner reduced latency by up to 27% compared with the baseline. "
            "On Coast, accuracy improved by 6 percentage points against the baseline. "
            "On Ridge, the planner achieved a success rate of 76%."
        )
        facts = claims(study(text))
        self.assertEqual(
            [(f.relation, f.unit, f.values) for f in facts],
            [("decrease", "%", ("27",)), ("increase", "pp", ("6",)), ("level", "%", ("76",))],
        )
        self.assertEqual(facts[0].qualifier, "maximum")
        self.assertEqual(facts[0].scope, "On Valley")
        self.assertFalse(supported(replace(facts[0], qualifier="mean"), study(text).primary))
        self.assertFalse(supported(replace(facts[0], scope="On Coast"), study(text).primary))

    def test_observations_keep_scope_and_measurements_even_without_a_template(self):
        from radar.evidence import observations

        item = replace(ready_dataset()[0], text=MULTI)
        d = decide([item], NOW)[0]
        first, second = observations(d)
        self.assertIn("920 examples", first.context)
        self.assertIn("430 examples", second.quote)
        self.assertEqual(first.source, item.id)
        self.assertIn(("82", "ms"), second.measurements)
        self.assertEqual(second.claims[0].metric, "latency")
        self.assertEqual(observations(replace(d, status="withdrawn")), ())

    def test_never_merge_values_across_sentences(self):
        from radar.evidence import grounded

        text = "Accuracy reached 61% on the first task. Accuracy reached 85% on a different task."
        self.assertFalse(
            grounded(
                study(text), dict(summary="Accuracy improved from 61% to 85%.", evidence=[text])
            )
        )
