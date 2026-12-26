import io
import os
import pty
import re
import select
import signal
import subprocess
import sys
import tempfile
import termios
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from radar import cli, reader
from radar.archive import Archive
from tests.test_archive import NOW, ready_dataset


class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = {**os.environ, "RADAR_HOME": tmp.name, "RADAR_LANG": "es"}

    def test_no_tty(self):
        for args in (["demo"], ["--offline"], ["saved"], ["week"], ["stats"]):
            out = subprocess.run(
                [sys.executable, "-m", "radar", *args],
                env=self.env,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            self.assertNotIn("\x1b", out.stdout)
            if args == ["demo"]:
                self.assertIn("DEMO", out.stdout)
                self.assertFalse(list(self.home.iterdir()))

    def test_no_inference(self):
        self.home.joinpath("config.toml").write_text('[ollama]\nmodel="local"\nmode="hibrido"')
        with (
            patch.dict(os.environ, self.env),
            patch("radar.language.infer") as model,
            patch("radar.feeds.fetch") as network,
        ):
            with (
                redirect_stdout(io.StringIO()),
                patch("sys.stdin", io.StringIO('{"items":[],"as_of":"2026-01-01T02:00Z"}')),
            ):
                for cmd in ("evaluate", "demo", "--offline", "stats", "saved", "week"):
                    with patch.object(sys, "argv", ["radar", cmd]):
                        self.assertEqual(cli.main(), 0)
                network.assert_not_called()
                with patch("radar.sync.synchronize"), patch.object(sys, "argv", ["radar", "sync"]):
                    cli.main()
            model.assert_not_called()

    def test_keyboard(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        termios.tcsetwinsize(slave, (24, 80))
        self.env.pop("LINES", None)
        self.env.pop("COLUMNS", None)
        before = termios.tcgetattr(slave)
        proc = subprocess.Popen(
            [sys.executable, "-m", "radar", "demo"],
            env=self.env,
            stdin=slave,
            stdout=slave,
            stderr=slave,
        )
        self.addCleanup(proc.wait, 3)
        self.addCleanup(lambda: proc.kill() if proc.poll() is None else None)

        def screen():
            data = b""
            self.assertTrue(select.select([master], [], [], 5)[0])
            while select.select([master], [], [], 0.04)[0]:
                data += os.read(master, 16384)
            # A PTY can emit repeated carriage returns before LF. Only LF advances a row.
            frame = data.decode().split("\x1b[2J")[-1].replace("\r", "")
            return re.sub(r"\x1b\[[0-9;]*m", "", frame)

        start = screen()
        self.assertIn("DEMO", start)
        self.assertLessEqual(len(start.splitlines()), 24)
        for k, expected in [
            ("\x1b[B", "02"),
            ("\x1b[A", "01"),
            ("\t", "Índice"),
            ("5", "Mis preferencias"),
            ("a", "Avisos"),
            ("\t", "Índice"),
            ("1", "Hoy"),
            ("r", "Sin conexión"),
            ("6", "Hasta dónde llega la prueba"),
            ("g", "Guardado"),
            ("\t", "Índice"),
            ("3", "Guardados"),
            ("g", "Quitado"),
            ("d", "Cambio deshecho"),
            ("\t", "Índice"),
            ("1", "Hoy"),
            ("6", "Hasta dónde llega la prueba"),
            ("+", "Más prioridad para Robótica"),
            ("-", "Menos prioridad para Robótica"),
            ("d", "Cambio deshecho"),
            ("e", "https://"),
            ("b", "Por qué importa"),
            ("b", "Leído"),
            ("?", "Atajos"),
        ]:
            os.write(master, k.encode())
            self.assertIn(expected, screen())
        termios.tcsetwinsize(slave, (19, 33))
        os.write(master, b"b")
        self.assertLessEqual(max(map(len, screen().splitlines())), 33)
        proc.send_signal(signal.SIGINT)
        self.assertEqual(proc.wait(3), 130)
        # Darwin sets PENDIN on restoring ICANON until the next terminal read.
        os.set_blocking(slave, False)
        with self.assertRaises(BlockingIOError):
            os.read(slave, 1)
        self.assertEqual(termios.tcgetattr(slave), before)
        self.assertFalse(list(self.home.iterdir()))

    def test_full_page(self):
        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(ready_dataset(), NOW)
        cards = db.listing("today", NOW)[:5]
        screen = reader.front(cards, [None] * 5, "RADAR", 79, 0)
        self.assertLessEqual(len(screen.splitlines()), 24)
        self.assertLessEqual(max(map(len, screen.splitlines())), 79)
        header = "RADAR · Cobertura parcial"
        self.assertNotIn("superó", reader._empty("today", header))
        for c in cards:
            db.action(c.key, "read")
        done = reader.front(db.listing("today", NOW)[:5], [None] * 5, header, 79, 0)
        self.assertIn("Edición leída", done)
        self.assertIn("Cobertura parcial", done)

    def test_shared_source_and_spacing(self):
        import re
        from dataclasses import replace

        db = Archive(":memory:")
        self.addCleanup(db.close)
        db.ingest(
            [
                replace(p, source="Archivo · Autor " + str(i), kind="preprint")
                for i, p in enumerate(ready_dataset())
            ],
            NOW,
        )
        cards = db.listing("today", NOW)[:5]
        summaries = [
            {
                "title": "Un hallazgo con una explicación",
                "summary": "Una oración con los resultados y la comparación. Otra oración explica el alcance del cambio y sus límites.",
            }
        ] * 5
        for width in (79, 116):
            out = reader.front(
                cards, summaries, "RADAR    11 dic · 20:27    4/4 fuentes", width, 0, styled=True
            )
            self.assertIn("\033[1m", out)
            plain = re.sub(r"\033\[[0-9;]*m", "", out)
            self.assertEqual(plain.count("preprint"), 1)
            self.assertLessEqual(len(plain.splitlines()), 24)
            self.assertLessEqual(max(map(len, plain.splitlines())), width)
            self.assertEqual(plain.count("sus límites."), 5)
            self.assertGreaterEqual(plain.count("\n\n"), 5)
            self.assertIn("    4/4 fuentes", plain)
            self.assertNotIn("…", plain)
        self.assertNotIn("\033", reader.front(cards, summaries, "RADAR", 79))
