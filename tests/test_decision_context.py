import unittest
from dataclasses import replace
from unittest.mock import patch

from radar.archive import Archive
from radar.core import RULE_VERSION
from radar.discovery import similar
from radar.editorial import _groups
from radar.i18n import using
from radar.projects import advice
from radar.reader import detail
from tests.test_archive import NOW
from tests.test_code_release import PAPER, revision


class DecisionContext(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.base = "Inspection robot identifies damaged pipes in a controlled test "
        self.body = "The inspection robot examined the same industrial pipes and located 35 hidden faults across 60 test runs."

    def item(self, tag, suffix):
        return replace(
            PAPER,
            id=tag,
            work_id=None,
            kind="news",
            feed="",
            url="https://example.org/" + tag,
            title=self.base + suffix,
            text=self.body,
            version="",
        )

    def test_material_distinctions(self):
        for left, right in [
            ("under remote control", "under remote supervision"),
            ("via teleoperation", "autonomously"),
            ("in simulation", "on physical hardware"),
            ("en simulación", "con hardware físico"),
            ("con teleoperación", "de forma autónoma"),
            ("fully autonomous", "partially autonomous"),
            ("runs faster", "runs slower"),
        ]:
            with self.subTest(left=left):
                a, b = self.item("a", left), self.item("b", right)
                self.assertFalse(similar(a.title, b.title))
                self.assertEqual(len(_groups([a, b])), 2)

    def test_reposts_and_explicit_identity(self):
        a, b = self.item("a", "in simulation"), self.item("b", "in simulation")
        self.assertTrue(similar(a.title, "Show HN: " + b.title))
        self.assertEqual(len(_groups([a, b])), 1)
        self.assertEqual(
            len(_groups([a, replace(b, url=a.url, title=self.base + "in the field")])), 1
        )
        self.assertTrue(similar(self.base + "by remote control", self.base + "via teleoperation"))

    def test_split_preserves_one_owner(self):
        items = [self.item("a", "autonomously"), self.item("b", "via teleoperation")]
        with (
            patch("radar.editorial._similar", return_value=True),
            patch("radar.archive.RULE_VERSION", "old"),
        ):
            self.db.ingest(items, NOW)
        (key,) = [r[0] for r in self.db.conn.execute("select key from works")]
        for action in ("save", "read", "useful"):
            self.db.action(key, action)
        self.db.ingest([], NOW)
        cards = [self.db.get(row[0]) for row in self.db.conn.execute("select key from works")]
        self.assertEqual(len(cards), 2)
        for c in cards:
            self.assertEqual((c.read, c.saved, c.vote), (c.key == key,) * 3)
            self.assertEqual(c.rule, RULE_VERSION)
        self.assertEqual(
            self.db.conn.execute("select count(*) from decisions where rule='old'").fetchone()[0], 1
        )

    def test_revision(self):
        self.db.ingest([PAPER], NOW)
        self.db.ingest([revision()], NOW)
        card = self.db.listing("today", NOW)[0]
        self.assertIn("v1 → v2", " ".join(detail(card)))
        self.assertIn(PAPER.url, detail(card, evidence=True))

    def test_project_signal(self):
        self.assertFalse(advice("Robot breaks world record in sorting"))
        self.assertFalse(advice("Un robot rompe el récord de velocidad"))

        self.assertIn(
            "Compatibilidad", advice("Build runner 2.0 no longer supports legacy plugins")
        )
        self.assertIn("Corrección", advice("Build runner fixes a regression in offline builds"))
        self.assertFalse(advice("Build runner might fix a regression in offline builds"))
        self.assertFalse(advice("Build runner no elimina el soporte para plugins"))

    def test_conditions(self):
        self.db.ingest([PAPER], NOW)
        card = self.db.listing("today", NOW)[0]
        for lang, heading in (("es", "Condiciones"), ("en", "Conditions")):
            with using(lang):
                sentence = "We measured throughput at Q4 with 16 GB VRAM and 8192 tokens."
                item = replace(PAPER, text=sentence)
                current = replace(
                    card, decision=replace(card.decision, primary=item, passage=sentence)
                )
                lines = detail(current)
                self.assertIn(heading, " ".join(lines))
                self.assertIn(sentence, " ".join(lines))

    def test_conditions_do_not_infer_autonomy_from_training(self):
        from radar.conditions import conditions

        item = self.item("a", "in trials")
        for text in (
            "The robot was trained with teleoperated examples.",
            "The robot was not tested autonomously.",
            "The robot may be tested under remote control.",
            "The robot was tested with 50 parcels.",
            "The robot was tested autonomously in a previous study.",
            "The robot was tested at a distance.",
            "We tested a dataset about autonomous robots.",
            "We tested the autonomous robot in training.",
        ):
            self.assertIsNone(conditions(replace(item, text=text)))
        for text in (
            "El robot completó la prueba en simulación.",
            "The robot completed the trial under remote supervision.",
            "El robot se probó con control remoto.",
        ):
            self.assertEqual(conditions(replace(item, text=text))[1], text)

    def test_distinct_body_passes_both_filters(self):
        from unittest.mock import Mock

        from radar.archive import Card
        from radar.core import Decision
        from radar.explore import with_week
        from radar.preferences import Preferences

        left = replace(self.item("a", ""), text=self.body + " The robot was tested in simulation.")
        right = replace(
            self.item("b", ""), text=self.body + " The robot was tested on physical hardware."
        )
        self.assertEqual(len(_groups([left, right])), 2)
        db = Mock()
        db.listing.return_value = []
        db.preferences.return_value = Preferences([])

        def card(i):
            decision = Decision(i, (i,), "weekly", (), (), i.text, 10, NOW)
            return Card(i.id, decision, False, False, 0, False, NOW, "test")

        with (
            using("en"),
            patch("radar.castellano.publishable", return_value=True),
            patch("radar.discovery.score", return_value=85),
        ):
            selected, _ = with_week(db, NOW, [card(left), card(right)])
            self.assertEqual({c.key for c in selected}, {"a", "b"})
            for other in (
                replace(right, text=left.text),
                replace(right, text=left.text, source="Another"),
            ):
                selected, _ = with_week(db, NOW, [card(left), card(other)])
                self.assertEqual(len(selected), 1)

    def test_same_words_distinct_versions_or_negation(self):
        for a, b in [
            ("v1.2", "v1.3"),
            ("with human assistance", "without human assistance"),
            ("at 12 GB", "at 24 GB"),
            ("in 20 ms", "in 20 seconds"),
        ]:
            with self.subTest(a=a):
                left, right = self.item("a", a), self.item("b", b)
                self.assertEqual(len(_groups([left, right])), 2)
                self.assertFalse(similar(left.title, right.title))

    def test_attribution_and_action(self):
        from radar.projects import project_advice

        item = self.item("c", "")
        release = replace(item, title="Runner v4.2 drops support for legacy builds")
        self.assertIn("legacy builds", project_advice(release))
        self.assertIn("Comunidad", project_advice(replace(release, kind="community")))
        self.assertIn(
            "Reporte",
            project_advice(
                replace(release, kind="community", title="Runner v4.2 breaks offline builds")
            ),
        )
        self.assertFalse(
            project_advice(replace(release, title="Runner v4.2 breaks offline builds?"))
        )

    def test_specific_conditions_and_ambiguity(self):
        from radar.conditions import conditions

        for sentence, label in [
            ("The robot completed the trial autonomously.", "Autonomía"),
            ("The robot was tested via teleoperation.", "Teleoperación"),
            ("El robot completó la prueba en simulación.", "Simulación"),
            ("The robot was tested under remote supervision.", "Supervisión"),
            ("The robot completed the trial partially autonomously.", "Autonomía parcial"),
        ]:
            item = replace(self.item("x", ""), text=sentence)
            self.assertIn(label, conditions(item)[0])

    def test_revision_evidence_and_withdrawal(self):
        import json

        from radar.exports import render

        self.db.ingest([PAPER], NOW)
        card = self.db.listing("today", NOW)[0]
        before = replace(PAPER, text="We tested 36 bridges.", version="v1")
        now = replace(PAPER, text="We tested 45 bridges.", version="v2")
        card = replace(card, previous=before, decision=replace(card.decision, primary=now))
        proof = detail(card, evidence=True)
        self.assertIn("Antes · We tested 36 bridges.", proof)
        self.assertIn("Ahora · We tested 45 bridges.", proof)

        def export(c):
            return json.loads(render([c], [None], "today", False, set(), "json", False))["stories"][
                0
            ]

        self.assertIn("v1 → v2", export(card)["revision"])
        withdrawn = replace(card, decision=replace(card.decision, status="withdrawn"))
        self.assertIsNone(export(withdrawn)["revision"])
        self.assertNotIn("Antes · We tested 36 bridges.", detail(withdrawn, evidence=True))
