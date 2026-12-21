import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from radar.archive import Archive
from tests.audit_evidence import audit, findings
from tests.test_archive import NOW, ready_dataset


class EvidenceAudit(unittest.TestCase):
    def test_control_is_matched_without_modifying_snapshot(self):
        item = ready_dataset()[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f"{NOW.date()}.db"
            with closing(Archive(path)) as db:
                db.ingest([item], NOW)
            labels = [{"fecha": path.stem, "fuente": item.url, "prioridad": "P"}]
            before = path.read_bytes()
            (result,) = audit(path, labels)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(result["findings"], 1)
            self.assertEqual(result["stage"], "headline")
            self.assertFalse(result["early"])
            self.assertFalse(result["cut_inside_sentence"])

    def test_mismatched_replay_fails_closed(self):
        with closing(Archive(":memory:")) as db:
            db.ingest(ready_dataset(), NOW)
            d = db.listing("week", NOW)[0].decision
            with self.assertRaises(ValueError):
                findings(replace(d, score=d.score + 1))
