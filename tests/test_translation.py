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
        valid = dict(titulo="Notas", traduccion="Dos notas", explicacion="Agrupa notas.")
        self.assertTrue(decode(valid, "Two notes"))
        for extra in (
            dict(prompt="Inventado"),
            dict(explicacion="Prompt: escribí"),
            dict(traduccion="42 notas"),
        ):
            self.assertFalse(decode(valid | extra, "Two notes"))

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
                traduccion="Uso IA para revisar notas.",
                explicacion="Detecta tareas sin responsable.",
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
