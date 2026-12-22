import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

from radar import demo
from radar.archive import Archive, local_day
from radar.core import Item, canonical_url, clean, normalize_work, parse_time
from tests.test_editorial import POSITIVES

NOW = datetime.fromisoformat("2026-07-03T02:55:00Z")


def dataset():
    return [
        Item(**dict(row, published_at=parse_time(row["published_at"]))) for row in POSITIVES[:6]
    ]


def ready_dataset():
    """Fully renderable results for persistence and pagination tests."""
    return [
        replace(
            p,
            text=f"We evaluated a neural classifier on {820 + i} samples. The error rate dropped from {30 + i}% to 4% compared with the previous algorithm at matched accuracy.",
        )
        for i, p in enumerate(dataset())
    ]


class History(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "data.db"
        self.db = Archive(self.path)
        self.addCleanup(lambda: self.db.close())

    def test_demo(self):
        self.db.ingest(demo.entries(NOW), NOW)
        self.assertEqual(len(self.db.listing("today", NOW)), 3)
        self.assertEqual(len(self.db.listing("follow", NOW)), 1)

    def test_full_cycle(self):
        db = self.db
        db.ingest(ready_dataset(), NOW)
        db.ingest(ready_dataset(), NOW)
        self.assertEqual(len(db.listing("week", NOW)), 6)
        self.assertEqual(len(db.listing("today", NOW)), 6)
        self.assertEqual(db.count_slots(), 0)
        shown = db.listing("today", NOW, pin=True)
        self.assertEqual(db.count_slots(), 6)
        self.assertFalse(any(card.read for card in shown))
        key = shown[2].key
        db.action(key, "save")
        self.assertFalse(db.get(key).read)
        db.action(key, "read")
        db.action(key, "useful")
        undo = db.action(key, "irrelevant")
        db.restore(key, undo)
        db.close()
        self.db = db = Archive(self.path)
        self.assertEqual(
            [c.key for c in shown], [c.key for c in db.listing("today", NOW, pin=True)]
        )
        self.assertTrue(db.get(key).read)
        self.assertEqual(db.get(key).vote, 1)
        self.assertEqual([c.key for c in db.listing("saved", NOW)], [key])
        later = NOW + timedelta(minutes=5)
        self.assertNotEqual(local_day(later), local_day(NOW))
        self.assertFalse(db.listing("today", later, pin=True))
        self.assertEqual(len(db.listing("week", later)), 6)
        self.assertFalse(db.listing("today", later + timedelta(days=4)))
        db.action(key, "save")
        self.assertFalse(db.listing("saved", later))

    def test_vacancies_and_expiry(self):
        db = self.db
        db.ingest(ready_dataset()[2:4], NOW)
        first = db.listing("today", NOW, pin=True)
        db.ingest(ready_dataset(), NOW)
        self.assertEqual(
            [c.key for c in db.listing("today", NOW, pin=True)][:2], [c.key for c in first]
        )
        later = NOW + timedelta(days=4)
        self.assertEqual(db.listing("today", later), [])
        self.assertEqual(len(db.listing("week", later)), 6)
        self.assertEqual(db.listing("week", later + timedelta(days=4)), [])

    def test_withdrawal(self):
        db = self.db
        paper = ready_dataset()[0]
        db.ingest([paper], NOW)
        (card,) = db.listing("today", NOW, pin=True)
        db.action(card.key, "save")
        notice = replace(
            paper,
            id="aviso",
            title="Aviso de la revista",
            text="La revista retiró el artículo por un error en los datos.",
        )
        db.ingest([notice], NOW + timedelta(days=10))
        (saved,) = db.listing("saved", NOW + timedelta(days=10))
        self.assertEqual(saved.decision.status, "withdrawn")
        self.assertEqual(saved.decision.primary.text, notice.text)

    def test_recheck(self):
        paper = ready_dataset()[0]
        db = self.db
        db.ingest([replace(paper, text="", title="Una red neuronal para detectar fisuras")], NOW)
        self.assertEqual(len(db.listing("follow", NOW)), 1)
        db.ingest([paper], NOW)
        self.assertEqual(len(db.listing("today", NOW)), 1)

    def test_normalize(self):
        self.assertEqual(
            canonical_url("HTTPS://Foo.TLD:443/p?x=2&utm_source=3&x=4#start"),
            "https://foo.tld/p?x=2&x=4",
        )
        self.assertEqual(
            normalize_work("https://arxiv.org/pdf/2510.12345v2.pdf"), "arxiv:2510.12345"
        )
        self.assertEqual(normalize_work("https://doi.org/10.2345/A1"), "doi:10.2345/a1")
        self.assertEqual(clean("\x1b[35m<b>Texto</b>\u202e\x07 <script>foo()</script>"), "Texto")

    def test_new_arxiv_version_without_new_date(self):
        db = self.db
        paper = replace(ready_dataset()[0], work_id="arxiv:2501.12345", version="v1")
        db.ingest([paper], NOW)
        (old,) = db.listing("today", NOW, True)
        db.action(old.key, "save")
        updated = replace(
            paper,
            text="Correction. The previous data were incomplete. We cannot confirm the earlier result.",
            version="v2",
            published_at=None,
        )
        db.ingest([updated], NOW + timedelta(hours=1))
        (card,) = db.listing("saved", NOW)
        self.assertTrue(card.changed)
        self.assertEqual(card.decision.primary.text, updated.text)
        self.assertEqual(card.decision.published_at, paper.published_at)
        self.assertEqual(db.listing("week", NOW), [])
        self.assertEqual(db.count_slots(), 1)

    def test_saved_comparison_uses_original_snapshot_until_resaved(self):
        from radar.settings import Settings
        from radar.terminal import Session

        paper = replace(ready_dataset()[0], work_id="arxiv:2606.34567", version="v1")
        self.db.ingest([paper], NOW)
        key = self.db.listing("today", NOW, True)[0].key
        self.db.action(key, "save")
        self.db.ingest([replace(paper, text=paper.text + "   ")], NOW)
        self.assertFalse(self.db.get(key).revised_since_save)
        for version in ("v2", "v3"):
            self.db.ingest([replace(paper, version=version)], NOW + timedelta(hours=1))
        undo = self.db.action(key, "save")
        self.db.restore(key, undo)

        def saved():
            ui = Session(self.db, Settings(()), "saved", NOW + timedelta(hours=2), True, False)
            ui.styled = False
            return ui.frame(80, 24)

        card = self.db.get(key)
        same = replace(card.decision.primary, text="Pressure in μPa")
        before = replace(same, text=r"Pressure in $\mu$Pa")
        formatted = replace(card, saved_item=before, decision=replace(card.decision, primary=same))
        self.assertFalse(formatted.revised_since_save)
        self.assertIn("Desde que guardaste · v1 → v3", saved())
        self.db.action(key, "save")
        self.db.action(key, "save")
        self.assertNotIn("Desde que guardaste", saved())

    def test_copy_edits_do_not_flag_a_revision(self):
        from radar.conditions import revision_note

        original = replace(ready_dataset()[0], title="A low-cost delivery robot",
                           text="The team have tested a low-cost robot in 15 trials.")
        edited = replace(original, title="A low cost delivery robot",
                         text="The team has tested a low cost robot in 15 trials.")
        self.db.ingest([original], NOW)
        key = self.db.conn.execute("SELECT key FROM works").fetchone()[0]
        self.db.action(key, "save")
        self.db.ingest([edited], NOW + timedelta(hours=1))
        card = self.db.get(key)
        self.assertEqual(card.decision.primary.text, edited.text)
        self.assertFalse(card.changed)
        self.assertFalse(card.revised_since_save)
        self.assertFalse(revision_note(card))
        for text in (edited.text.replace("15", "25"), edited.text.replace("tested", "not tested")):
            revised = replace(edited, text=text)
            self.assertTrue(revision_note(replace(card, previous=original,
                                                  decision=replace(card.decision, primary=revised))))

    def test_pending_becomes_current(self):
        pending = replace(ready_dataset()[0], published_at=NOW + timedelta(minutes=1))
        self.db.ingest([pending], NOW)
        self.assertEqual(self.db.listing("today", NOW), [])
        self.assertEqual(len(self.db.listing("follow", NOW)), 1)
        when = NOW + timedelta(minutes=5)
        self.db.ingest([], when)
        self.assertEqual(len(self.db.listing("today", when)), 1)
