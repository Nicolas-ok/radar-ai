import unittest
from unittest.mock import patch

from radar.i18n import using
from radar.reader import priority_heading
from radar.translation import decode, local_model


class Translation(unittest.TestCase):
    def test_tiers(self):
        with using("es"):
            self.assertEqual(priority_heading(0, 2), "Lo imprescindible · 2")
            self.assertEqual(priority_heading(3, 10), "También te puede interesar · 7")

    def test_reject_additions(self):
        valid = dict(
            titulo="Notas", resumen="Dos notas", evidencia="1"
        )
        self.assertEqual(decode(valid, "Notes", ["Two notes"])["context"], "")
        for extra in (
            dict(prompt="Inventado"),
            dict(resumen="Prompt: escribí"),
            dict(resumen="42 notas"),
            dict(resumen="Notas }"),
            dict(resumen="Notas 📝"),
            dict(explicacion="Dos notas."),
            dict(evidencia="2"),
        ):
            self.assertFalse(decode(valid | extra, "Notes", ["Two notes"]))

    def test_feed_context_and_cache(self):
        from types import SimpleNamespace

        from radar.translation import blocks, digest

        text = "We take questions. " * 90 + "Compare the labels with yesterday's file. " * 40
        item = SimpleNamespace(
            kind="news", title="Weekly review", id="key", feed="willison", text=text
        )
        d = SimpleNamespace(primary=item, passage="We take questions.", status="eligible")
        parts = blocks(d)
        self.assertEqual(len(parts), 2)
        self.assertIn("Compare the labels", parts[1])
        self.assertTrue(all(part in text[:2400] for part in parts))
        before = digest(d)
        item.text = text.replace("labels", "results")
        self.assertNotEqual(before, digest(d))

    def test_only_selected_evidence_can_supply_numbers(self):
        data = dict(
            titulo="Archivo",
            resumen="Revisó 12 archivos.",
            evidencia="1",
        )
        spans = ["A file was moved.", "Checked 12 files for duplicates."]
        self.assertFalse(decode(data, "Folders", spans))
        data["evidencia"] = "2"
        self.assertEqual(decode(data, "Folders", spans)["evidence"], ["Folders", spans[1]])

    @patch("radar.translation._post")
    def test_remote_rejected(self, post):
        post.return_value = dict(
            model_info={"name": "test"}, details={"format": "gguf"}, remote_host="cloud"
        )
        self.assertFalse(local_model(11434))

    def test_background_cache_and_original(self):
        import json
        import tempfile
        from datetime import UTC, datetime
        from pathlib import Path

        from radar import settings, translation
        from radar.archive import Archive
        from radar.core import Item
        from radar.feeds import SOURCES
        from radar.terminal import Session

        now = datetime.now(UTC)
        body = "I use an AI assistant to turn meeting notes into decisions and flag missing owners."
        item = Item(
            "sample",
            "Writer",
            "news",
            now,
            "https://simonwillison.net/2026/Jun/2/meeting/",
            None,
            "How I prepare my weekly review",
            body,
            feed="willison",
        )
        with (
            tempfile.TemporaryDirectory() as folder,
            using("es"),
            patch.dict("os.environ", RADAR_HOME=folder),
        ):
            home = Path(folder)
            (home / "config.toml").write_text("[preferences]\nqwen=true\nbilingual=true\n")
            conf = settings.load(home, SOURCES)
            db = Archive(home / "radar.sqlite3")
            self.addCleanup(db.close)
            db.ingest([item], now)
            with patch("radar.translation.subprocess.Popen") as spawn:
                offline = Session(db, conf, "today", now, True, False)
                self.assertIn(body, offline.summary(offline.card)["evidence"])
                spawn.assert_not_called()
                session = Session(db, conf, "today", now, False, False)
                spawn.assert_called_once()
                self.assertIn("Lo imprescindible · 1", session.frame(100, 30))
            response = dict(
                titulo="Mi revisión",
                resumen="Uso IA para revisar notas.",
                evidencia="1",
            )
            with patch("radar.translation.serving"), patch("radar.translation._post") as post:
                post.side_effect = [
                    dict(details={"format": "gguf"}, model_info={"arch": "local"}),
                    dict(done_reason="stop", response=json.dumps(response)),
                ]
                translation.run([session.card.key])
                translation.run([session.card.key])
                self.assertEqual(post.call_count, 2)
            self.assertIn("Mi revisión", session.frame(100, 30))
            self.assertIn("Qwen", session.frame(100, 30))
            session.show_evidence()
            self.assertEqual(session.summary(session.card)["summary"], body)
