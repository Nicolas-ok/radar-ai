"""Entry points for reading, updating and deterministic evaluation."""

from __future__ import annotations

import argparse
import fcntl
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import UTC, datetime

from . import __version__
from .core import RULE_VERSION, clean

HELP = """RADAR · Hallazgos de inteligencia artificial

  radar             Abrir la edición de hoy
  radar --ollama    Redacción local opcional para la edición de hoy
  radar --offline   Consultar solo el archivo local
  radar pilot       Evaluar nuevas fuentes sin modificar Pliego
  radar sync        Actualizar los canales que correspondan
  radar week        Recuperar los últimos siete días
  radar saved       Ver guardados y avisos de retiro
  radar follow      Revisar los casos en seguimiento
  radar stats       Ver cobertura, descartes y votos
  radar --version   Ver versión del lector y de las reglas
  radar why ID      Inspeccionar una decisión
  radar demo        Probar con datos ficticios en memoria
  radar compare     Comparar modos en perfiles sintéticos aislados
  radar score RUTA  Medir errores y utilidad de una revisión a ciegas
  radar evaluate    Evaluar un objeto JSON desde stdin

Tab abre el índice y las preferencias. Usá n/p para cambiar de página y 1–9 y 0 para leer una historia de la página visible.
Las consultas sin terminal no consumen lugares ni marcan lecturas."""


def _evaluate():
    from .editorial import evaluate

    data = json.load(sys.stdin)
    print(json.dumps(evaluate(data)))
    return 0


def _update(home, db, config):
    from .sync import synchronize

    with (home / "sync.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return "Ya hay una actualización en curso."
        synchronize(db, config, datetime.now(UTC))
    return ""


def _background():
    # A single, bounded invocation. No installed services or inherited terminal.
    return subprocess.Popen(
        [sys.executable, "-m", "radar", "sync"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def _run(args):
    from . import feeds, settings, sync
    from .archive import Archive

    now = datetime.now(UTC)
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    if args.command == "score":
        from .compare import score

        return score(args.id)
    if args.command == "compare":
        from .compare import run

        return run(args.offline)
    if args.command == "demo":
        from . import demo, reader

        with closing(Archive(":memory:")) as db:
            db.ingest(demo.entries(now), now)
            return reader.show(db, settings.Settings(()), "today", now, tty, True, True)
    home = settings.profile()
    if args.command == "pilot":
        from .pilot import run

        return run(home, args.offline, _update)
    conf = settings.load(home, feeds.SOURCES)
    if args.ollama:
        from dataclasses import replace

        conf = replace(
            conf,
            mode="redaccion",
            model=conf.model or "qwen3:4b-instruct",
            input_tokens=max(8192, conf.input_tokens),
            timeout=120,
            on_demand=True,
        )
    with closing(Archive(home / "radar.sqlite3", personalize=conf.personalize)) as db:
        if args.command == "sync":
            note = "" if args.offline else _update(home, db, conf)
            print(sync.coverage(db, conf, datetime.now(UTC)))
            print(*sync.health_lines(db, conf), sep="\n")
            if note:
                print(note)
            current = db.health()
            return (
                0
                if "_sync" not in current and any(current.get(k, {}).get("ok") for k in conf.active)
                else 1
            )
        from . import reader
        from .archive import stamp

        # A previously future-dated work may now qualify even without a new feed.
        if db.conn.execute(
            """SELECT 1 FROM works w JOIN decisions d ON d.id=w.latest
                 WHERE rule<>? OR (published>made AND published<=?) LIMIT 1""",
            (RULE_VERSION, stamp(now)),
        ).fetchone():
            db.ingest([], now)

        if args.command == "stats":
            reader.stats(db, conf, now)
        elif args.command == "why":
            reader.why(db, args.id, now)
        else:
            if args.command == "today" and not args.offline:
                needs = sync.due(db, conf, now)
                cached = any(row.get("valid") for row in db.health().values())
                from .live import Options

                # The interactive base reader already owns a bounded refresh worker.
                live = tty and conf.policy == "base" and Options.load(home).auto
                if needs and not cached and not live:
                    if tty:
                        print("Consultando las fuentes…", flush=True)
                    _update(home, db, conf)
                    now = datetime.now(UTC)
                    needs = []
                if needs and not tty:
                    _background()
            if args.ollama and tty and not args.offline:
                from .local_server import serving

                with serving(conf.port):
                    return reader.show(db, conf, args.command, now, tty, False, False)
            return reader.show(db, conf, args.command, now, tty, args.offline, False)
    return 0


def main():
    parser = argparse.ArgumentParser(prog="radar", add_help=False)
    parser.add_argument(
        "--version", action="version", version=f"RADAR {__version__} · reglas {RULE_VERSION}"
    )
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("--ollama", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("command", nargs="?", default="today")
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    if args.help:
        print(HELP)
        return 0
    if (
        (args.ollama and args.command != "today")
        or args.command
        not in "today pilot sync week saved follow stats why demo compare score evaluate".split()
        or (args.command in ("why", "score")) != bool(args.id)
    ):
        print(HELP, file=sys.stderr)
        return 2
    try:
        if args.command == "evaluate":
            return _evaluate()
        return _run(args)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as error:
        print("RADAR · " + clean(str(error)), file=sys.stderr)
        return 2
