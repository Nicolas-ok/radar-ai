import unittest
from dataclasses import replace
from unittest.mock import patch

from radar.archive import Archive
from radar.exports import story_text
from radar.i18n import using
from radar.settings import Settings
from radar.terminal import Session
from tests.test_archive import NOW, ready_dataset


class CopyStory(unittest.TestCase):
    def setUp(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(ready_dataset(), NOW)
        self.ui = Session(db, Settings(()), "today", NOW, True, False)

    def test_text_preserves_context_and_safe_source(self):
        card = self.ui.card
        brief = dict(title="A trial", news=True, summary="Fewer errors.",
                     context="Faster review.", limit="One site only.")
        with using("en"):
            text = story_text(card, brief)
            self.assertIn("Original excerpt · Fewer errors.", text)
            for part in (brief["context"], brief["limit"], card.decision.primary.url, card.decision.primary.source):
                self.assertIn(part, text)
            self.assertNotIn(card.key, text)
            withdrawn = replace(card, decision=replace(card.decision, status="withdrawn"))
            text = story_text(withdrawn, brief)
            self.assertIn("withdrew", text)
            self.assertNotIn("Fewer errors", text)

    @patch("radar.terminal.copy_text", return_value=True)
    def test_copy_without_marking_read_or_changing_view(self, copy):
        ui = self.ui
        for view in ("list", "detail", "evidence"):
            ui.view = view
            ui.handle("y")
            self.assertEqual(ui.view, view)
            self.assertFalse(ui.db.get(ui.card.key).read)
            self.assertIn(ui.card.decision.primary.url, copy.call_args.args[0])
        ui.view = "list"
        ui.handle("/")
        ui.handle("y")
        self.assertEqual(copy.call_count, 3)

    @patch("radar.terminal.copy_text", return_value=False)
    def test_no_false_success(self, copy):
        with using("en"):
            self.ui.handle("y")
            self.assertIn("Clipboard unavailable", self.ui.message)
