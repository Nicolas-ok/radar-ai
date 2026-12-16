import unittest
from dataclasses import replace
from datetime import timedelta

from radar.archive import Archive
from radar.explore import with_week
from radar.reader import detail
from tests.test_archive import NOW, ready_dataset

URL = "https://github.com/rail-lab/inspection"
PAPER = replace(
    ready_dataset()[0],
    feed="arxiv",
    kind="preprint",
    source="arXiv",
    work_id="arxiv:2607.01234",
    url="https://arxiv.org/abs/2607.01234",
    version="v1",
)


def revision(message="Our code is now available at "):
    return replace(
        PAPER, version="v2", published_at=None, text=PAPER.text + " " + message + URL + "."
    )


class CodeRelease(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.db.ingest([PAPER], NOW)
        (self.card,) = self.db.listing("today", NOW, True)
        self.db.action(self.card.key, "read")

    def test_update_survives_age_and_is_acknowledged_on_open(self):
        later = NOW + timedelta(days=12)
        self.db.action(self.card.key, "save")
        self.db.ingest([revision()], later)
        cards, recap = with_week(self.db, later, [], curated=True)
        (card,) = cards
        self.assertFalse(recap)
        self.assertEqual(card.key, self.card.key)
        self.assertTrue(card.saved and card.read and card.code_pending)
        self.db.action(card.key, "read")
        self.assertIn(URL, detail(self.db.get(card.key)))
        self.db.ingest([replace(revision(), feed="arxiv_apps")], later)
        self.assertFalse(with_week(self.db, later, [])[0])

    def test_no_promise_or_baseline(self):
        for message in ("Our code will be available at ", "We used baseline code from "):
            self.db.ingest([revision(message)], NOW)
            self.assertFalse(self.db.get(self.card.key).code_pending)

    def test_no_repeat_for_existing_link_or_unread_work(self):
        for paper, read in [(replace(PAPER, text=revision().text), True), (PAPER, False)]:
            db = Archive(":memory:")
            self.addCleanup(db.close)
            db.ingest([paper], NOW)
            (card,) = db.listing("today", NOW)
            if read:
                db.action(card.key, "read")
            db.ingest([revision()], NOW)
            self.assertFalse(db.get(card.key).code_pending)

    def test_update_takes_one_slot_and_respects_downvote(self):
        self.db.ingest([revision()], NOW)
        others = [replace(self.card, key=str(i), read=False) for i in range(10)]
        cards, _ = with_week(self.db, NOW, others)
        self.assertEqual(len(cards), 10)
        self.assertEqual(cards[0].key, self.card.key)
        self.db.action(self.card.key, "irrelevant")
        self.assertFalse(with_week(self.db, NOW, [])[0])
