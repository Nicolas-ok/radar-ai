"""Entry points for reading, updating and deterministic evaluation."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime

from . import __version__, settings
from .core import RULE_VERSION, clean
from .i18n import detect, notice, tr, using

HELP = """RADAR · Usos prácticos de IA, herramientas e investigación en tu terminal

  radar             Abrir la edición de hoy
  radar --ollama    Redacción local opcional para la edición de hoy
  radar --lang es   Elegir idioma (auto, es, en)
  radar --format json|markdown   Exportar la selección
  radar --include-text           Incluir texto local en la exportación
  radar --bilingual Incluir originales en español e inglés\n  radar --plain     Leer en texto plano sin controles de terminal
  radar --links     Una URL por línea o junto a cada nota con --plain
  radar --offline   Consultar solo el archivo local
  radar pilot       Evaluar nuevas fuentes en un perfil aparte
  radar sync        Actualizar los canales que correspondan
  radar week        Recuperar los últimos siete días
  radar watch NOMBRE / unwatch NOMBRE / projects    Seguir, quitar o ver proyectos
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


HELP_EN = """RADAR · A daily terminal briefing on practical AI workflows, tools and research

  radar             Open today's edition
  radar --lang en   Choose a language (auto, es, en)
  radar --format json|markdown   Export the selection
  radar --include-text           Include local source text in the export
  radar --bilingual Include Spanish and English originals\n  radar --plain     Read plain text without terminal controls
  radar --links     One URL per line or alongside each story with --plain
  radar --offline   Read the local archive only
  radar --ollama    Use optional local drafts for today
  radar sync        Refresh sources that are due
  radar week        Browse the last seven days
  radar watch NAME / unwatch NAME / projects    Follow, remove or list projects
  radar saved       Read saved stories and withdrawal notices
  radar follow      Review studies on the watchlist
  radar stats       See coverage, exclusions and votes
  radar --version   Show app and editorial rule versions
  radar why ID      Inspect a selection decision
  radar demo        Explore six fictional stories offline
  radar pilot       Test additional sources in a separate profile
  radar compare     Compare modes on synthetic data
  radar score PATH  Score a blind review
  radar evaluate    Evaluate JSON from stdin

Tab opens the index and preferences. Use n/p for pages and 1–9 or 0 to read.
Piped output does not reserve slots or mark stories as read."""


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
            return tr("Ya hay una actualización en curso.", "An update is already running.")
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
        env={**os.environ, "RADAR_LANG": tr("es", "en")},
    )


def _run(args):
    from . import feeds, settings, sync
    from .archive import Archive

    now = datetime.now(UTC)
    linear = args.plain or args.links or args.format
    tty = not linear and sys.stdin.isatty() and sys.stdout.isatty()
    links = ("inline" if args.plain else "only") if args.links else None
    output = dict(links=links, export=args.format, include_text=args.include_text)
    if args.command == "score":
        from .compare import score

        return score(args.id)
    if args.command == "compare":
        from .compare import run

        return run(args.offline)
    if args.command == "demo":
        from . import demo, reader

        with closing(Archive(":memory:")) as db, demo.sample(now) as (items, conf):
            if args.bilingual:
                conf = replace(conf, bilingual=True)
            db.ingest(items, now)
            return reader.show(db, conf, "today", now, tty, True, True, **output)
    home = settings.profile()
    if args.command == "pilot":
        from .pilot import run

        return run(home, args.offline, _update)
    conf = settings.load(home, feeds.SOURCES)
    if args.bilingual:
        conf = replace(conf, bilingual=True)
    if args.ollama:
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

        if args.command in ("watch", "unwatch", "projects"):
            from .projects import report, watch

            if args.command != "projects":
                watch(db, args.id, remove=args.command == "unwatch")
            print(report(db, now))
        elif args.command == "stats":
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
                        print(tr("Consultando las fuentes…", "Checking sources…"), flush=True)
                    _update(home, db, conf)
                    now = datetime.now(UTC)
                    needs = []
                if needs and not tty:
                    _background()
            if args.ollama and tty and not args.offline:
                from .local_server import serving

                with serving(conf.port):
                    return reader.show(db, conf, args.command, now, tty, False, False)
            return reader.show(db, conf, args.command, now, tty, args.offline, False, **output)
    return 0


def main():
    # Resolve before --help/--version, without creating a profile for demo or help.
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--lang", choices=("auto", "es", "en"))
    args, _ = pre.parse_known_args()
    try:
        lang = detect(args.lang, settings.config_dir(settings.profile()))
    except (ValueError, OSError) as exc:
        print("RADAR · " + clean(str(exc)), file=sys.stderr)
        return 2
    with using(lang):
        return _main(pre)


def _main(pre):
    parser = argparse.ArgumentParser(
        prog="radar", add_help=False, parents=[pre], allow_abbrev=False
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"RADAR {__version__} · " + tr("reglas", "rules") + f" {RULE_VERSION}",
    )
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("--ollama", action="store_true")
    parser.add_argument("--format", choices=("markdown", "json"))
    parser.add_argument("--include-text", action="store_true")
    parser.add_argument("--bilingual", action="store_true")
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--links", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("command", nargs="?", default="today")
    parser.add_argument("id", nargs="?")
    args = parser.parse_args()
    if args.help:
        print(tr(HELP, HELP_EN))
        return 0
    if (
        (args.include_text and not args.format)
        or (args.format and (args.plain or args.links))
        or (
            (args.plain or args.links or args.format)
            and (args.ollama or args.command not in ("today", "week", "saved", "follow", "demo"))
        )
        or (args.ollama and args.command != "today")
        or args.command
        not in "today pilot sync week saved follow watch unwatch projects stats why demo compare score evaluate".split()
        or (args.command in ("why", "score", "watch", "unwatch")) != bool(args.id)
    ):
        print(tr(HELP, HELP_EN), file=sys.stderr)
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
        print("RADAR · " + notice(clean(str(error))), file=sys.stderr)
        return 2
