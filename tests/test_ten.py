import unittest
from dataclasses import replace
from datetime import timedelta

from radar.editorial import decide
from tests.test_archive import NOW, dataset, ready_dataset


class Evidence(unittest.TestCase):
    def test_direct_rates(self):
        for other, status in [(22, "eligible"), (90, "follow")]:
            sample = replace(
                dataset()[0],
                text=f"We evaluated a neural robot controller in 200 simulated tasks. The controller achieved a success rate of 91%, compared with {other}% for the original hand-coded policy.",
            )
            self.assertEqual(decide([sample], NOW)[0].status, status)

    def test_linked_method(self):
        p = replace(
            dataset()[0],
            title="Forecasting with reinforcement learning",
            text="We apply reinforcement learning to capacity planning. We introduce Budget Control (BCP) for this task. The policy uses a running average. A fixed parameter controls the update. Experiments on 12 benchmarks show that BCP reduces prediction error by 21% relative to the baselines.",
        )
        self.assertEqual(decide([p], NOW)[0].status, "eligible")
        unrelated = replace(p, text=p.text.replace("BCP reduces", "another tool reduces"))
        self.assertNotEqual(decide([unrelated], NOW)[0].status, "eligible")


def eleven():
    return [
        replace(
            ready_dataset()[i % 6], work_id=f"trial:{i}", url=f"https://example.org/{i}", id=str(i)
        )
        for i in range(11)
    ]


class Edition(unittest.TestCase):
    def test_ten(self):
        from radar.archive import Archive

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(eleven(), NOW)
        self.assertEqual(len(db.listing("today", NOW)), 10)
        self.assertEqual(db.count_slots(), 0)
        shown = db.listing("today", NOW, True)
        self.assertEqual(db.count_slots(), 10)
        self.assertEqual(len(db.listing("week", NOW)), 11)
        (last,) = db.listing("today", NOW + timedelta(minutes=6), True)
        self.assertNotIn(last.key, [c.key for c in shown])
