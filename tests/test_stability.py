import json
import os
from dataclasses import replace
from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch

from radar import sync
from radar.archive import Archive
from radar.editorial import _material, decide
from radar.settings import Settings
from radar.terminal import keypress
from tests.test_archive import NOW, dataset


class Stability(TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)

    def test_split(self):
        p = next(x for x in dataset() if x.id == "cota")
        q = next(x for x in dataset() if x.id == "grietas")
        posts = [
            replace(p, work_id="", id=str(j), url=f"https://example.org/{j}") for j in range(2)
        ]
        self.db.ingest(posts, NOW)
        row = self.db.conn.execute(
            "select raw,work from publications where substr(fingerprint,1,12)<>work"
        ).fetchone()
        key = row["work"]
        self.db.action(key, "save")
        new = replace(q, url=json.loads(row["raw"])["url"])
        self.db.ingest([new], NOW)
        self.assertTrue(self.db.get(key).saved)
        self.assertEqual(self.db.get(key).decision.primary.title, p.title)
        self.assertEqual(
            self.db.conn.execute("select count(distinct work) from publications").fetchone()[0], 2
        )
        self.db.ingest([*posts, new], NOW)
        self.assertEqual(self.db.conn.execute("select sum(saved) from works").fetchone()[0], 1)

    def test_failure(self):
        conf = Settings(("mit",))
        with (
            patch("radar.feeds.fetch", return_value=sync.feeds.Batch([], total=0)),
            patch.object(self.db, "ingest", side_effect=StopIteration("private")),
        ):
            with self.assertRaises(RuntimeError):
                sync.synchronize(self.db, conf, NOW)
        msg = " ".join(sync.health_lines(self.db, conf))
        self.assertIn("StopIteration", msg)
        self.assertNotIn("private", msg)
        self.assertFalse(sync.due(self.db, conf, NOW + timedelta(minutes=1)))
        self.assertTrue(sync.due(self.db, conf, NOW + timedelta(minutes=16)))

    def test_levels(self):
        for phrase in (
            "reaches 52% accuracy, higher than the baseline",
            "achieved 61% accuracy and outperformed older models",
            "obtained 55% precision on the test set",
        ):
            self.assertFalse(_material(phrase))
            p = replace(
                dataset()[4],
                text="Our new neural OCR model runs without a server. We tested on 16 phones. The new model "
                + phrase
                + " on the test dataset. We provide evaluation scripts.",
            )
            self.assertNotEqual(decide([p], NOW)[0].status, "eligible")
        for phrase in (
            "reduced latency by 20%",
            "accuracy improved by 12 percentage points",
            "a 17% reduction in cost",
        ):
            self.assertTrue(_material(phrase))

    def test_controls(self):
        for seq in (b"\x1b[1;2B", b"\x1b[1;5A", b"\x1b[200~q1go+-\x1b[201~"):
            a, b = os.pipe()
            try:
                os.write(b, seq + b"k")
                self.assertEqual(keypress(a), "")
                self.assertEqual(keypress(a), "k")
            finally:
                os.close(a)
                os.close(b)

    def test_limit_kept(self):
        limit = (
            "Our evaluation was limited to "
            + "one region with many conditions, " * 6
            + "excluding winter."
        )
        p = dataset()[4]
        self.assertIn(
            limit, " ".join(decide([replace(p, text=p.text + " " + limit)], NOW)[0].reasons)
        )

    def test_estimate_is_not_a_payment(self):
        from radar.castellano import _outcome

        text = "The parts retained 70% of estimated strength at 18% lower raw-material cost."
        self.assertIn("sería", _outcome(text)[0])

    def test_scoped_change(self):
        from radar.editorial import _AI

        self.assertFalse(_AI.search("neural activity in the brain"))
        self.assertTrue(_AI.search("a neural network"))
        self.assertTrue(_AI.search("a neural classifier"))
        self.assertFalse(_material("higher than the baseline on 80% of tests"))
        self.assertFalse(_material("ranked higher on a dataset labeled by 30% of annotators"))

    def test_typeset_difference(self):
        from radar.plain import notation

        for text in (
            r"outperformed the baseline by $9.25$ percentage points",
            r"outperformed the baseline by 9.25 percentage points",
        ):
            self.assertTrue(_material(notation(text)))

    def test_failure_cleared(self):
        from radar.feeds import Batch

        conf = Settings(("mit",))
        with patch("radar.feeds.fetch", return_value=Batch([], total=0)):
            with patch.object(self.db, "ingest", side_effect=ValueError("private")):
                with self.assertRaises(RuntimeError):
                    sync.synchronize(self.db, conf, NOW)
            sync.synchronize(self.db, conf, NOW + timedelta(minutes=16))
        self.assertNotIn("_sync", self.db.health())
        self.assertTrue(self.db.health()["mit"]["ok"])

    def test_alternate_family(self):
        from radar.feeds import _PublicHTTPS

        addresses = [
            (0, 0, 0, "", (ip, 443))
            for ip in ("2606:4700:4700::1111", "2606:4700:4700::1001", "1.1.1.1")
        ]
        with (
            patch("socket.getaddrinfo", return_value=addresses),
            patch("socket.create_connection", side_effect=OSError) as dial,
        ):
            with self.assertRaises(OSError):
                _PublicHTTPS("example.invalid").connect()
        self.assertEqual(dial.call_args_list[-1].args[0][0], "1.1.1.1")

    def test_paraphrases_preserve_direction(self):
        p = dataset()[4]
        for sentence in (
            "Peak memory dropped from 9 GB to 4 GB compared with the previous model.",
            "Compared with the baseline, peak memory fell from 9 GB to 4 GB.",
            "Peak memory decreased from 9 GB to 4 GB compared to the baseline.",
        ):
            item = replace(p, text="We evaluated our neural OCR model on 25 phones. " + sentence)
            decision = decide([item], NOW)[0]
            self.assertEqual(decision.status, "eligible")
            self.assertIn(sentence, decision.passage)

    def test_fragmented_paste(self):
        from radar.terminal import Paste

        a, b = os.pipe()
        paste = Paste()
        try:
            os.write(b, b"\x1b[200~abc")
            self.assertEqual(keypress(a, paste), "")
            os.write(b, b"1+q\x1b[201~j")
            self.assertEqual(keypress(a, paste), "")
            self.assertEqual(keypress(a, paste), "j")
        finally:
            os.close(a)
            os.close(b)
