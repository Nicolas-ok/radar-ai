from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase

from radar.castellano import brief, publishable
from radar.editorial import _review
from tests.test_archive import dataset


def finding(text):
    p = replace(dataset()[0], title="Evaluating neural classifiers", text=text)
    return SimpleNamespace(primary=p, passage=text, status="eligible", score=12, signals=())


class Quality(TestCase):
    def test_not_a_replication(self):
        d = finding(
            "We analyze neural networks for classification. Our analysis demonstrates non-vanishing gradients in neural networks independently of the original training algorithm."
        )
        self.assertNotIn("réplica con resultado negativo", _review(d.primary).signals)

    def test_separate_test(self):
        d = finding(
            "Validation accuracy increased from 42.5% to 67.3%. Accuracy on a held-out test set remained near chance."
        )
        b = brief(d)
        self.assertIn("azar", b["summary"])
        self.assertIn("67,3%", b["summary"])
        self.assertTrue(publishable(d))

    def test_unknown_scope(self):
        d = finding(
            "The neural network shows an overall improvement of 18% over other methods on image datasets."
        )
        self.assertFalse(publishable(d))

    def test_unresolved_contrast(self):
        d = finding(
            "Validation accuracy increased from 42% to 65%. However, the improvement disappeared on external data."
        )
        self.assertFalse(publishable(d))

    def test_joint_outcome_requires_same_comparison(self):
        d = finding(
            "On Model-X, tuning yielded an accuracy improvement of 4.2% over standard training with a 2.7x reduction in training time."
        )
        self.assertTrue(publishable(d))
        b = brief(d)
        self.assertIn("4,2%", b["summary"])
        self.assertIn("2,7", b["summary"])
        self.assertIn("Model-X", b["limit"])
        self.assertFalse(
            publishable(finding(d.passage.replace("with a", "but another study found a")))
        )

    def test_repair_only_today(self):
        from datetime import timedelta

        from radar.archive import Archive, local_day
        from tests.test_archive import NOW, ready_dataset

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(dataset() + ready_dataset()[1:2], NOW)
        keys = [r[0] for r in db.conn.execute("select key from works order by position")]
        keep = [k for k in keys if publishable(db.get(k).decision)]
        drop = next(k for k in keys if k not in keep)
        self.assertTrue(keep)
        day = local_day(NOW)
        yesterday = local_day(NOW - timedelta(days=1))
        db.conn.executemany(
            "INSERT INTO slots VALUES (?,?,?)",
            [(yesterday, 1, drop), (day, 1, drop), (day, 2, keep[0])],
        )
        for action in ("save", "read", "useful"):
            db.action(drop, action)
        db.conn.execute("UPDATE decisions SET rule='2.9'")
        db.ingest([], NOW)
        db.ingest([], NOW)
        self.assertEqual(db.conn.execute("select count(*) from edition_history").fetchone()[0], 2)
        self.assertEqual(
            db.conn.execute("select work from slots where day=?", (yesterday,)).fetchone()[0], drop
        )
        self.assertEqual(db.listing("today", NOW, True)[0].key, keep[0])
        card = db.get(drop)
        self.assertTrue(card.saved and card.read and card.vote == 1)
        self.assertNotIn(drop, [c.key for c in db.listing("today", NOW)])

    def test_title_is_an_outcome(self):
        from radar.castellano import edition_brief
        from radar.i18n import using

        d = finding(
            "A neural classifier was evaluated on 500 images. Accuracy went from 48% to 89% compared with a baseline."
        )
        for lang in ("en", "es"):
            with using(lang):
                result = edition_brief(d)
                self.assertIn("89%", result["title"])

    def test_random_labels_are_not_real_targets(self):
        d = finding(
            "With random labels, validation accuracy increased from 40% to 64%. Independent test accuracy stayed near chance."
        )
        self.assertIn("al azar", brief(d)["limit"])

    def test_replication_mention_is_not_an_attempt(self):
        d = finding(
            "We evaluated a neural classifier and published replication materials. We found no significant benefit on the independent training data."
        )
        self.assertNotIn("réplica con resultado negativo", _review(d.primary).signals)
