"""Configuración explícita por perfil. Sin cambios globales."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

TEMPLATE = """# Fuentes habilitadas. Dejá al menos una.
[sources]
arxiv = true
# arxiv_apps = false  # Desactivar el canal de aplicaciones
mit = true
openai = true
deepmind = true
# materials = true
# robotics = true
# efficiency = true
# pubmed = true
# ieee_ai = true
# ieee_robot = true
# bair = true
# msr = true
# xataka_robots = true
# xataka_ai = true
# robot_report = true
# willison = true
# hacker_news = true
# show_hn = true
# github_log = true
# hugging_face = true
# nvidia_dev = true
# tech_ai = true

[preferences]
language = "auto"  # auto, en, es
personalize = true
semantic = false

[ollama]
# Nombre exacto de un modelo instalado localmente. Vacío desactiva Ollama.
model = ""
port = 11434
timeout = 10
# auto, base, redaccion o hibrido. Cambiá revision si reemplazás un modelo bajo el mismo nombre.
mode = "auto"
revision = "1"
reviews = 5
drafts = 5
input_tokens = 4096
review_output = 96
draft_output = 500
"""


@dataclass(frozen=True)
class Settings:
    active: tuple[str, ...]
    model: str = ""
    port: int = 11434
    timeout: float = 10
    mode: str = "auto"
    revision: str = "1"
    reviews: int = 5
    drafts: int = 5
    input_tokens: int = 4096
    review_output: int = 96
    draft_output: int = 500

    personalize: bool = True
    on_demand: bool = False
    semantic: bool = False
    language: str = "auto"

    @property
    def curated(self):
        # Research-only profiles retain their dedicated findings list.
        from .feeds import DIGEST

        return any(k in DIGEST for k in self.active)

    @property
    def policy(self):
        if not self.model or self.mode == "base":
            return "base"
        return "hibrido" if self.mode == "hibrido" else "redaccion"


def profile() -> Path:
    return Path(os.getenv("RADAR_HOME") or "~/.radar").expanduser()


def load(home: Path, available) -> Settings:
    home.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = home / "config.toml"
    if not path.exists():
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write(TEMPLATE)
        except FileExistsError:
            pass
    with path.open("rb") as file:
        data = tomllib.load(file)
    sources, ollama = data.get("sources", {}), data.get("ollama", {})
    preferences = data.get("preferences", {})
    if (
        not isinstance(preferences, dict)
        or preferences.keys() - {"personalize", "semantic", "language"}
        or preferences.get("language", "auto") not in ("en", "es", "auto")
        or type(preferences.get("semantic", False)) is not bool
        or type(preferences.get("personalize", True)) is not bool
    ):
        raise ValueError("Revisá [preferences] en config.toml")
    if (
        data.keys() - {"ollama", "sources", "preferences"}
        or not isinstance(sources, dict)
        or not isinstance(ollama, dict)
        or ollama.keys()
        - (
            Settings.__annotations__.keys()
            - {"active", "personalize", "on_demand", "semantic", "language"}
        )
        or sources.keys() - set(available)
        or any(type(v) is not bool for v in sources.values())
    ):
        raise ValueError(f"Revisá las opciones de {path}")

    active = tuple(
        k
        for k in available
        if sources.get(k, sources.get("arxiv", True) if k == "arxiv_apps" else True)
    )
    if not active:
        raise ValueError("Habilitá alguna fuente en config.toml")
    model = ollama.get("model", "")
    port, timeout = ollama.get("port", 11434), ollama.get("timeout", 10)
    if (
        not isinstance(model, str)
        or type(port) is not int
        or not 1 <= port <= 65535
        or type(timeout) not in (float, int)
        or not 1 <= timeout <= 60
    ):
        raise ValueError("Configuración de Ollama inválida")
    options = Settings(active, **preferences, **{**ollama, "model": model.strip()})
    if (
        options.mode not in ("auto", "base", "redaccion", "hibrido")
        or not isinstance(options.revision, str)
        or any(
            type(x) is not int or not 0 <= x <= 1000000
            for x in (
                options.reviews,
                options.drafts,
                options.input_tokens,
                options.review_output,
                options.draft_output,
            )
        )
    ):
        raise ValueError("Revisá el modo y los presupuestos en config.toml")
    return options
