import io
import json
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from radar import compare, inference, language
from radar.archive import Archive
from radar.settings import Settings
from tests.test_language import LOCAL, answer
from tests.test_v2 import fake


class Comparison(unittest.TestCase):
    def test_panel_one_workload(self):
        with patch("radar.language.infer", side_effect=fake):
            for _, now, items, gold in compare.batches():
                for mode in ("base", "redaccion", "hibrido"):
                    with closing(Archive(":memory:")) as db:
                        stats, _ = compare._trial(
                            db, Settings((), "local", mode=mode), now, items, gold
                        )
                    self.assertEqual(stats["duplicados"], 0)
                    self.assertEqual(stats["intentos"] == 0, mode == "base")
                    self.assertEqual([p[1] for p in stats["fases"][1:]], [0, 0, 0])
                    self.assertEqual(stats["tokens"], stats["intentos"] * 341)

    def test_blind_ratings(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("radar.compare.mkdtemp", return_value=tmp),
            redirect_stdout(io.StringIO()) as output,
        ):
            with patch("radar.compare.settings.profile", return_value=Path(tmp)):
                compare.run(True)
            path = Path(tmp) / "revision.json"
            rows = json.loads(path.read_text())
            self.assertNotIn("base", rows[0])
            rows[0].update(error_factual=False, castellano_util=True)
            path.write_text(json.dumps(rows))
            compare.score(tmp)
            self.assertIn("error_factual · 0/1", output.getvalue())
            self.assertIn("castellano_util · 1/1", output.getvalue())
            self.assertIn("error_factual · Sin datos", output.getvalue())

    @patch("radar.language.HTTPConnection")
    def test_review_ids_and_measurement(self, connect):
        conf = Settings((), "local", mode="hibrido")
        for sources in (["1"], ["8"], ["2", "1"], []):
            connect.return_value.getresponse.side_effect = [
                answer(LOCAL),
                answer(
                    {
                        "done": True,
                        "response": json.dumps({"code": "comparable", "sources": sources}),
                        "prompt_eval_count": 220,
                        "eval_count": 36,
                    }
                ),
            ]
            usage = {}
            out = language.infer({"1": "Measured error went from 40% to 12%."}, conf, True, usage)
            self.assertEqual(bool(out), sources == ["1"])
            self.assertEqual((usage["input"], usage["output"]), (220, 36))

    def test_review_hard_gates(self):
        from tests.test_v2 import AMB, NOW

        with closing(Archive(":memory:")) as db, patch("radar.language.infer") as model:
            items = [
                replace(AMB, id=str(i), work_id=str(i), url=f"https://site.invalid/{i}", **change)
                for i, change in enumerate(
                    [{"published_at": None}, {"kind": "news"}, {"text": "The paper was withdrawn."}]
                )
            ]
            db.ingest(items, NOW)
            self.assertEqual(
                inference.select(db, Settings((), "local", mode="hibrido"), NOW), ([], [])
            )
            model.assert_not_called()
