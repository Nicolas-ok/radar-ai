import unittest
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from radar.archive import Archive
from tests.test_archive import NOW, dataset


def article(n, title):
    return replace(
        dataset()[0],
        id=str(n),
        work_id=f"doc:{n}",
        url=f"https://example.org/{n}",
        title=title,
        text="We evaluated a neural classifier on 800 samples. The error rate dropped from 22% to 4% compared with the previous algorithm at matched accuracy.",
    )


class Learning(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "archive.db"
        self.db = Archive(self.path)
        self.addCleanup(self.db.close)
        self.db.ingest(
            [article(0, "Robótica en invernaderos"), article(1, "Wind power forecasting")], NOW
        )
        self.seen = self.db.listing("today", NOW, True)
        self.robot, self.wind = [c.key for c in self.seen]
        self.later = NOW + timedelta(minutes=10)
        self.db.ingest(
            [
                article(2, "Wind energy prediction"),
                article(3, "Network routing"),
                article(4, "Neural robot navigation"),
            ],
            self.later,
        )

    def order(self, db=None):
        return [
            c.decision.primary.work_id.split(":")[-1]
            for c in (db or self.db).listing("today", self.later)
        ]

    def test_reversible_local_and_stable(self):
        db = self.db
        self.assertEqual(self.order(), ["2", "3", "4"])
        db.action(self.robot, "useful")
        db.action(self.wind, "irrelevant")
        self.assertEqual(self.order(), ["4", "3", "2"])
        with closing(Archive(self.path)) as reopened:
            self.assertEqual(self.order(reopened), self.order())
        previous = db.action(self.robot, "irrelevant")
        self.assertEqual(self.order()[0], "3")
        db.restore(self.robot, previous)
        fixed = db.listing("today", self.later, True)
        db.action(self.wind, "useful")
        self.assertEqual(fixed, db.listing("today", self.later, True))
        self.assertEqual(db.count_slots(), 5)

    def test_cutoff(self):
        db = self.db
        db.ingest([article(n, "Técnicas de conteo") for n in range(10, 19)], self.later)
        db.action(self.wind, "irrelevant")
        db.action(self.robot, "useful")
        self.assertEqual(len(self.order()), 10)
        self.assertEqual(self.order()[0], "4")
        self.assertNotIn("2", self.order())
        self.assertEqual(len(db.listing("week", self.later)), 14)

    def test_opt_out(self):
        self.db.action(self.robot, "useful")
        with closing(Archive(self.path, personalize=False)) as db:
            self.assertEqual(self.order(db), ["2", "3", "4"])

    def test_gates_and_no_self_vote(self):
        db = self.db
        db.action(self.robot, "useful")
        db.ingest(
            [
                replace(article(7, "Robot control"), kind="news"),
                replace(article(8, "Robot control"), published_at=None),
            ],
            self.later,
        )
        self.assertEqual(set(self.order()), {"2", "3", "4"})
        self.assertEqual(db.preferences().adjust(self.seen[0])[0], 0)
        db.ingest(
            [
                replace(
                    article(0, "Robótica en invernaderos"), text="The authors retract this paper."
                )
            ],
            self.later,
        )
        self.assertEqual(self.order(), ["2", "3", "4"])

    def test_incidental_mention(self):
        from radar.preferences import topics

        p = article(7, "Improving alloys with machine learning")
        p = replace(p, text="Other projects use coding agents. " + p.text)
        self.assertEqual(topics(p), ("Materiales",))

    def test_snapshot_and_change(self):
        db = self.db
        db.action(self.robot, "useful")
        picked = db.listing("today", self.later, True)

        def snapshot():
            return db.conn.execute(
                "SELECT preference FROM ranking WHERE work=?", (picked[0].key,)
            ).fetchone()[0]

        original = snapshot()
        self.assertGreater(original, 0)
        db.action(self.robot, "irrelevant")
        self.assertEqual(original, snapshot())
        self.assertLess(db.preferences().adjust(picked[0])[0], 0)


class Balance(unittest.TestCase):
    def test_near_ties_only(self):
        from radar.preferences import curate

        labels = ["Robótica"] * 10 + ["Clima", "Medicina"]
        scores = [20] * 3 + [16] * 7 + [15, 10]
        self.assertEqual(curate(scores, labels, 10, set(), {10, 11})[:4], [0, 1, 2, 10])
        self.assertNotIn(11, curate(scores, labels, 10, set(), {10, 11})[:10])

    def test_one_discovery(self):
        from radar.preferences import curate

        labels = ["Robótica"] * 10 + ["Clima", "Medicina"]
        scores = [18] * 10 + [16, 16]
        order = curate(scores, labels, 10, {"Clima"}, {10, 11})
        self.assertEqual(order[:10], list(range(9)) + [11])
        self.assertEqual(sorted(order), list(range(12)))
        self.assertEqual(curate(scores, labels, 10, set(), set()), list(range(12)))

    def test_fixed_and_negative(self):
        from radar.preferences import curate

        self.assertEqual(
            curate([17, 16], ["Visión", "Medicina"], 1, set(), set(), ["Visión"] * 9, {1}), [0, 1]
        )
        self.assertEqual(
            curate([17, 16], ["Visión", "Medicina"], 1, set(), set(), ["Visión"] * 9), [1, 0]
        )
