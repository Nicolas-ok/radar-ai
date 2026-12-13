from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from radar.archive import Archive
from radar.inference import DRAFT, ask
from radar.settings import Settings
from tests.test_archive import NOW, dataset


class OptionalEditor(TestCase):
    def test_cached_draft_is_optional_and_keeps_pliego(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest([dataset()[4]], NOW)
        card = db.listing("today", NOW)[0]
        conf = Settings((), model="local", mode="redaccion")
        draft = dict(title="Un título", summary="Una explicación.", evidence=["source"])
        base = dict(short="Portada", context="Contexto", evidence=["original"])
        with patch("radar.language.infer", return_value=draft):
            ask(db, card, DRAFT, conf, NOW)
        self.assertIsNone(db.summary(card.decision, Settings(())))
        self.assertIsNone(db.summary(card.decision, replace(conf, mode="base")))
        with patch("radar.castellano.brief", return_value=base):
            result = db.summary(card.decision, conf)
        self.assertEqual(result["short"], "Portada")
        self.assertEqual(result["summary"], draft["summary"])
        self.assertEqual(result["evidence"], ["source", "original"])

    def test_local_editor_requests_one_focus(self):
        from radar.language import payload

        data = payload({"0": "An observation"}, Settings((), model="local"), False)
        self.assertEqual(data["format"]["properties"]["claims"]["maxItems"], 1)

    def test_existing_server_is_left_alone(self):
        from radar.local_server import serving

        with (
            patch("radar.local_server.available", return_value=True),
            patch("radar.local_server.Popen") as start,
        ):
            start.return_value.poll.return_value = None
            with serving(11434):
                pass
            start.assert_not_called()

    def test_own_server_stops_on_exit(self):
        from radar.local_server import serving

        with (
            patch("radar.local_server.available", side_effect=[False, True]),
            patch("radar.local_server.Popen") as start,
        ):
            start.return_value.poll.return_value = None
            with serving(11434):
                pass
            start.return_value.terminate.assert_called_once()

    def test_alternate_is_only_visible_after_a(self):
        from radar.terminal import Session

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest([dataset()[4]], NOW)
        conf = Settings((), model="local", on_demand=True)
        ui = Session(db, conf, "today", NOW, True, False)
        draft = dict(title="Otra mirada", summary="Texto generado.", evidence=["source"])
        with patch("radar.language.infer", return_value=draft):
            ask(db, ui.card, DRAFT, conf, NOW)
        ui.frame(90, 26)
        ui.handle("1")
        self.assertNotIn("Texto generado.", ui.frame(90, 26))
        ui.handle("a")
        self.assertIn("Texto generado.", ui.frame(90, 26))
        self.assertIn("Ollama", ui.frame(90, 26))
        ui.handle("a")
        self.assertNotIn("Texto generado.", ui.frame(90, 26))

    def test_editorial_hint_cannot_be_cited(self):
        from radar.language import _validate, payload

        doc = {
            "0": "The comparison was made under controlled conditions.",
            "guia": "La comparación se hizo bajo control.",
        }
        part = {"text": "La comparación se hizo bajo control.", "source": "guia"}
        data = payload(doc, Settings((), model="local"), False)
        self.assertNotIn(
            "guia", data["format"]["properties"]["title"]["properties"]["source"]["enum"]
        )
        self.assertIsNone(_validate({"title": part, "claims": [part]}, doc))
