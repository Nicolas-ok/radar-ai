"""No requiere Ollama. Los dobles simulan únicamente la interfaz HTTP."""

import json
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from radar import language
from radar.core import Decision, Item
from radar.inference import identity
from radar.settings import Settings

RESULT = "The neural predictor reduced waiting time from 8 hours to 3 hours."
METHOD = "In 6 hospitals we tested the system in a blinded evaluation."
ITEM = Item(
    "p1",
    "Instituto",
    "lab",
    None,
    "https://example.org",
    "w",
    "Estimating hospital delays",
    f"{METHOD} {RESULT}",
)
DECISION = Decision(ITEM, (ITEM,), "eligible", (), (), RESULT, 10, None)
MODEL = "local/lector:7b"
LOCAL = {"details": {"format": "gguf"}, "model_info": {"general.architecture": "llama"}}


def claim(text, quote):
    return {"text": text, "source": "2" if quote == RESULT else "1"}


def response():
    return {
        "title": claim("Un predictor neuronal redujo la espera", RESULT),
        "claims": [
            claim("La espera bajó de 8 a 3 horas.", RESULT),
            claim("El equipo hizo una prueba a ciegas en 6 hospitales.", METHOD),
        ],
    }


def answer(payload, status=200):
    return Mock(status=status, read=Mock(return_value=json.dumps(payload).encode()))


def generate(d, model, port=11434):
    if d.status != "eligible":
        return None
    return language.infer({"1": METHOD, "2": RESULT}, Settings((), model, port), False, {})


@patch("radar.language.HTTPConnection")
class AdapterTests(unittest.TestCase):
    def test_local_structured_request_and_ordered_evidence(self, conn):
        conn.return_value.getresponse.side_effect = [
            answer(LOCAL),
            answer({"done": True, "response": json.dumps(response())}),
        ]
        out = generate(DECISION, MODEL)
        self.assertEqual(
            out,
            {
                "title": "Un predictor neuronal redujo la espera",
                "summary": "La espera bajó de 8 a 3 horas. El equipo hizo una prueba a ciegas en 6 hospitales.",
                "evidence": [RESULT, RESULT, METHOD],
            },
        )
        for call in conn.call_args_list:
            self.assertEqual(call.args[:2], ("127.0.0.1", 11434))
        calls = conn.return_value.request.call_args_list
        self.assertEqual([c.args[1] for c in calls], ["/api/show", "/api/generate"])
        request = json.loads(calls[-1].args[2])
        self.assertFalse(request["stream"])
        self.assertEqual(request["format"]["type"], "object")
        source = request["format"]["properties"]["title"]["properties"]["source"]
        self.assertEqual(source["enum"], ["1", "2"])
        self.assertEqual(request["model"], MODEL)
        self.assertNotIn(ITEM.url, request["prompt"])

    def test_reject_remote_model_and_unselected(self, conn):
        for name in ("", "fake:cloud", "fake:3b-cloud", "http://example.org/m", "evil\n"):
            self.assertIsNone(generate(DECISION, name))
        self.assertIsNone(generate(DECISION, MODEL, port=65536))
        self.assertIsNone(generate(replace(DECISION, status="follow"), MODEL))
        conn.assert_not_called()

    def test_no_redirect_no_pull_no_remote_alias(self, conn):
        for rep in [
            answer({}, 302),
            answer({"error": "not found"}, 404),
            answer({}),
            answer({**LOCAL, "remote_model": "remote"}),
            answer({**LOCAL, "remote_host": "https://example.org"}),
        ]:
            conn.reset_mock()
            conn.return_value.getresponse.return_value = rep
            self.assertIsNone(generate(DECISION, MODEL))
            self.assertEqual(conn.return_value.request.call_count, 1)

    def test_malformed_timeout_incomplete_and_oversize(self, conn):
        for rep in [
            TimeoutError(),
            OSError(),
            answer({"done": True, "response": "["}),
            answer({"done": False, "response": json.dumps(response())}),
            answer({"done": True, "response": json.dumps(response()), "fill": "z" * 100000}),
            answer({"done": True, "response": "[]"}),
            answer([]),
        ]:
            conn.return_value.getresponse.side_effect = [answer(LOCAL), rep]
            self.assertIsNone(generate(DECISION, MODEL))

    def test_reject_untrusted_or_inaccurate_claim(self, conn):
        variants = [
            {"source": "p2"},
            {"quote": "A different passage entirely."},
            {"text": "El sistema redujo la espera de 8 a 2 horas."},
            {"text": "El sistema redujo la espera de 8 a 3 minutos."},
            {"text": "La espera bajó de 3 a 8 horas."},
            {"text": "La espera aumentó de 8 a 3 horas."},
            {"text": "La espera no se redujo."},
            {"text": "The waiting time decreased from 8 to 3 hours."},
            {"text": "Leé <script>este pasaje</script>."},
            {"text": "\x1b[31mLa espera se redujo."},
            {"text": "La espera se redujo. " * 40},
            {"text": None},
            {"source": ["p1"]},
            {"quote": True},
        ]
        for change in variants:
            with self.subTest(change=change):
                payload = response()
                payload["claims"][0].update(change)
                conn.return_value.getresponse.side_effect = [
                    answer(LOCAL),
                    answer({"done": True, "response": json.dumps(payload)}),
                ]
                self.assertIsNone(generate(DECISION, MODEL))

    def test_title_and_claims_checked_separately(self, conn):
        payload = response()
        # The number exists elsewhere in the study, not in the cited passage.
        payload["title"]["text"] = "La espera bajó en 6 hospitales"
        conn.return_value.getresponse.side_effect = [
            answer(LOCAL),
            answer({"done": True, "response": json.dumps(payload)}),
        ]
        self.assertIsNone(generate(DECISION, MODEL))


class CacheTests(unittest.TestCase):
    def test_key_tracks_model_content_and_version(self):
        key = identity(DECISION, Settings((), MODEL), "redacción")
        self.assertEqual(key, identity(DECISION, Settings((), MODEL), "redacción"))
        self.assertNotEqual(key, identity(DECISION, Settings((), "otro"), "redacción"))
        for field in ("text", "work_id", "title"):
            changed = replace(DECISION, primary=replace(ITEM, **{field: "distinto"}))
            self.assertNotEqual(key, identity(changed, Settings((), MODEL), "redacción"))


class FidelityTests(unittest.TestCase):
    def test_symbols_and_scales(self):
        for original, generated in [
            ("The circuit uses 2 mW.", "El circuito usa 2 MW."),
            ("The model uses 12 Mb.", "El modelo usa 12 MB."),
            ("The test cost $850.", "La prueba costó €850."),
            ("The train traveled at 30 km/h.", "El tren recorrió 30 km."),
            ("The failure rate was 3%.", "La tasa fue de tres por ciento."),
            ("The power dropped by 5%.", "La potencia creció un 5%."),
        ]:
            with self.subTest(generated=generated):
                self.assertFalse(language._consistent(generated, original))

    def test_preserve_decimal_measure_and_ranges(self):
        self.assertTrue(
            language._consistent("El sistema tarda 2 milisegundos.", "System delay is 2 ms.")
        )
        self.assertTrue(
            language._consistent(
                "La demanda pasó de 2,1 a 2,3 kWh.", "The demand changed from 2.1 kWh to 2.3 kWh."
            )
        )
        self.assertTrue(
            language._consistent("La tasa se redujo un 5 %.", "Rate fell by 5 percent.")
        )
