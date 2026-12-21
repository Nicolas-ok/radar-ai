import unittest
from dataclasses import replace

from radar.archive import Archive
from radar.i18n import using
from radar.projects import report, watch
from tests.test_archive import NOW
from tests.test_preferences import article


class ProjectChanges(unittest.TestCase):
    def setUp(self):
        self.db = Archive(":memory:")
        self.addCleanup(self.db.close)
        self.db.ingest([article(12, "Robot navigation")], NOW)
        self.d = self.db.listing("week", NOW)[0].decision

    def change(self, quote, title="Delta deployment update"):
        item = replace(self.d.primary, title=title, kind="news", text=quote)
        return replace(self.d, primary=item, status="weekly", passage=quote)

    def test_original_scope(self):
        from radar.projects import change_label

        for quote, label in [
            ("You can now export build logs on Linux.", "Nueva función"),
            ("We fixed a bug in workspace imports.", "Corrección"),
            ("La herramienta ahora permite firmar archivos.", "Nueva función"),
            ("Delta now supports offline builds in public preview.", "Vista previa"),
            ("We have deprecated the old upload endpoint.", "Compatibilidad"),
            ("Offline builds are now generally available.", "Disponibilidad"),
        ]:
            with self.subTest(quote=quote), using("es"):
                self.assertEqual(change_label(self.change(quote)), label)

    def test_skip_unclear_or_repeated(self):
        from radar.projects import change_label

        for quote in (
            "Can you now export files?",
            "Delta may add support for backups.",
            "Delta now supports import…",
            "Delta now supports import",
            "We have not fixed a bug in imports.",
            "You can now export logs, but this is not yet available.",
        ):
            self.assertFalse(change_label(self.change(quote)))
        q = "You can now export files."
        d = self.change(q)
        self.assertFalse(change_label(self.change(q, q)))
        self.assertFalse(change_label(replace(d, status="withdrawn")))
        self.assertFalse(change_label(replace(d, passage="You can now export secrets.")))
        self.assertFalse(change_label(replace(d, primary=replace(d.primary, kind="community"))))

    def test_both_reports(self):
        from unittest.mock import patch

        quote = "You can now export a route from the robot control panel."
        card = self.db.listing("week", NOW)[0]
        d = self.change(quote, card.decision.primary.title)
        watch(self.db, "Robot")
        with patch.object(self.db, "get", return_value=replace(card, decision=d)), using("en"):
            for interactive in (False, True):
                text = report(self.db, NOW, interactive)
                self.assertIn("New feature · " + quote, text)
                self.assertEqual(text.count(quote), 1)
                self.assertIn(d.primary.url, text)

    def test_cover_labels_only_the_followed_source_excerpt(self):
        from radar.edition import cover
        from radar.projects import patterns

        q = "You can now copy reports to the clipboard."
        d = self.change(q)
        c = replace(self.db.listing("week", NOW)[0], decision=d)

        def preview(width, text):
            story = dict(title=d.primary.title, news=True, summary=text)
            return cover(
                [c],
                [story],
                "today",
                0,
                1,
                "",
                width,
                30,
                False,
                "",
                "",
                True,
                watches=patterns(self.db),
            )

        with using("es"):
            self.assertNotIn("Nueva función", preview(112, q))
            watch(self.db, "Delta")
            for width in (80, 112):
                frame = preview(width, q)
                self.assertIn("Nueva función", frame)
                self.assertEqual(frame.count(q), 1)
                self.assertNotIn("Nueva función", preview(width, "Alternate summary."))

    def test_keep_existing_compatibility_advice(self):
        from unittest.mock import patch

        card = self.db.listing("week", NOW)[0]
        d = self.change(
            "The robot drops support for earlier drivers.", "Robot drops support for old drivers"
        )
        watch(self.db, "Robot")
        with patch.object(self.db, "get", return_value=replace(card, decision=d)), using("en"):
            self.assertIn("Before upgrading", report(self.db, NOW))
            self.assertIn(d.passage, report(self.db, NOW))
