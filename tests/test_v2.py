import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from radar import editorial
from radar.archive import Archive
from radar.inference import DRAFT, ask, drafts, report, select
from radar.settings import Settings
from tests.test_archive import NOW, dataset, ready_dataset

EN = dataset()[4]
AMB = replace(
    EN,
    id="h",
    work_id="study:amb",
    url="https://example.org/z",
    text="A neural classifier was evaluated on 2000 real samples. Its classification error was 8% versus 25% for the standard test at matched speed. We release the evaluation protocol.",
)
CONF = Settings((), "local")
RESULT = {"title": "Un modelo nuevo", "summary": "El modelo se evaluó.", "evidence": ["abc"]}


def fake(doc, conf, review, usage):
    usage.update(input=300, output=41)
    return {"code": "comparable", "sources": ["1", "2"]} if review else RESULT


class Inference(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "profile.db"
        self.db = Archive(self.path)
        self.addCleanup(self.db.close)
        self.db.ingest([EN], NOW)
        m = patch("radar.language.infer", side_effect=fake)
        self.model = m.start()
        self.addCleanup(m.stop)

    def test_technical_vocabulary(self):
        for name in ("backpropagation", "mixture-of-experts policy"):
            i = replace(
                EN,
                title="Memory budget",
                text=f"We evaluated a {name} on 40 devices for image recognition. Compared with the previous system, memory dropped from 8 GB to 2 GB at matched accuracy.",
            )
            self.assertEqual(editorial.decide([i], NOW)[0].status, "eligible")

    def test_base_and_offline(self):
        self.db.listing("today", NOW)
        cards, new = select(self.db, replace(CONF, mode="base"), NOW)
        drafts(self.db, new, replace(CONF, mode="base"), NOW)
        self.assertEqual(len(cards), 1)
        self.model.assert_not_called()

    def test_cache_and_correction(self):
        db = self.db
        other = ready_dataset()[1]
        db.ingest([other], NOW)
        cards, new = select(db, CONF, NOW)
        drafts(db, new, CONF, NOW)
        self.assertEqual(self.model.call_count, 2)
        db.ingest([replace(EN, id="echo", kind="news", url="https://other.example.net/")], NOW)
        cards, new = select(db, CONF, NOW)
        drafts(db, new, CONF, NOW)
        self.assertEqual(new, [])
        self.assertTrue(all(db.summary(c.decision, CONF) for c in cards))
        db.ingest([replace(EN, text=EN.text.replace("1.4", "2.6"))], NOW + timedelta(minutes=2))
        updated = db.listing("today", NOW)
        self.assertEqual(sum(bool(db.summary(c.decision, CONF)) for c in updated), 1)
        self.assertTrue(any(c.changed for c in updated))
        self.assertEqual(self.model.call_count, 2)
        db.ingest([replace(EN, text="The authors retract this study.")], NOW + timedelta(minutes=4))
        self.assertIn("withdrawn", [c.decision.status for c in db.listing("today", NOW)])
        self.assertEqual(self.model.call_count, 2)

    def test_hybrid(self):
        db = self.db
        db.ingest([AMB], NOW)
        self.assertEqual(len(db.listing("today", NOW)), 1)
        conf = replace(CONF, mode="hibrido")
        cards, new = select(db, conf, NOW)
        # A positive model review cannot supply missing editorial fields.
        self.assertEqual([card.decision.primary.work_id for card in new], [EN.work_id])
        self.assertEqual(self.model.call_count, 1)
        drafts(db, cards, conf, NOW)
        self.assertEqual(self.model.call_count, 2)
        self.assertEqual(select(db, conf, NOW)[1], [])
        self.assertEqual(self.model.call_count, 2)
        stats = list(report(db))
        self.assertEqual(sum(r["observed"] for r in stats), 2 * 341)

    def test_limits(self):
        self.db.ingest([AMB], NOW)
        conf = replace(CONF, mode="hibrido", reviews=0, drafts=0)
        cards, new = select(self.db, conf, NOW)
        self.assertEqual(len(cards), 1)
        drafts(self.db, new, conf, NOW)
        self.model.assert_not_called()
        self.assertEqual(sum(r["skipped"] for r in report(self.db)), 2)
        self.assertIsNone(ask(self.db, new[0], DRAFT, replace(CONF, input_tokens=10), NOW))
        self.model.assert_not_called()

    def test_concurrent_cache(self):
        card = self.db.listing("today", NOW)[0]

        def run(_):
            with closing(Archive(self.path)) as db:
                ask(db, card, DRAFT, CONF, NOW)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(run, range(6)))
        self.assertEqual(self.model.call_count, 1)
        # Los otros cinco pueden llegar mientras el primer pedido sigue reservado.
        states = dict(self.db.conn.execute("SELECT state,count(*) FROM inference GROUP BY state"))
        self.assertEqual(states.get("en curso", 0) + states.get("caché", 0), 5)
        self.assertEqual(ask(self.db, card, DRAFT, CONF, NOW), RESULT)
        self.assertEqual(self.model.call_count, 1)
        self.assertGreaterEqual(list(report(self.db))[0]["hits"], 1)

    def test_cooldown_and_recovery(self):
        self.model.side_effect = None
        self.model.return_value = None
        card = self.db.listing("today", NOW)[0]
        for delta in (0, 1, 15):
            ask(self.db, card, DRAFT, CONF, NOW + timedelta(minutes=delta))
        self.assertEqual(self.model.call_count, 2)
        self.assertEqual(sum(r["unknown"] for r in report(self.db)), 2)
