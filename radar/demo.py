"""Fuente sintética para leer sin red. Ninguna de estas entradas llega al perfil."""

import re
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta

from .core import Item


def entries(now: datetime) -> list[Item]:
    rows = [
        (
            "Red del Litoral",
            "lab",
            "Learning to sort parcels with a robotic arm",
            "We evaluated a neural network for robotic manipulation in a simulated warehouse. "
            "In simulations, task success rate increased from 46% to 78% compared with the baseline. "
            "We tested both systems on 1200 sorting tasks. We did not evaluate physical robots.",
        ),
        (
            "Taller Sur",
            "preprint",
            "Recognizing speech in crowded train stations",
            "We evaluated a neural network for speech recognition on 3200 recordings. "
            "In speech recognition, accuracy increased from 62% to 84% compared with the baseline. "
            "Testing was limited to one language.",
        ),
        (
            "Grupo Horizonte",
            "journal",
            "Training image classifiers with fewer updates",
            "We tested a deep learning model for image classification on two datasets. "
            "The model reduced training time by 35% compared with the baseline. "
            "We did not evaluate other hardware.",
        ),
        (
            "Boletín local",
            "news",
            "Un robot para ordenar paquetes",
            "Un diario resume el trabajo del almacén simulado.",
        ),
        (
            "Academia Central",
            "community",
            "Aprendé a automatizar tu día",
            "Comprá nuestro curso de IA con descuento. Últimos cupos.",
        ),
        (
            "Laboratorio Norte",
            "lab",
            "Una red neuronal para predecir incendios",
            "Presentamos una red neuronal que predice incendios forestales. "
            "Todavía no publicamos los resultados de la evaluación.",
        ),
    ]
    return [
        Item(
            f"nota{i}",
            source,
            kind,
            now - timedelta(hours=i + 1),
            f"https://ejemplo.invalid/{i}",
            f"demo:{0 if i == 3 else i}",
            title,
            text,
            feed="demo",
        )
        for i, (source, kind, title, text) in enumerate(rows)
    ]


@contextmanager
def sample(now):
    """Register fictional publishers only for this isolated demo invocation."""
    from . import feeds
    from .i18n import tr
    from .settings import Settings

    study = replace(
        entries(now)[0],
        published_at=now,
        title="A faster search for specialist models to sort parcels in simulation",
        text="We evaluated a neural network for robotic manipulation in a simulated warehouse. "
        "On ParcelNet, a search for specialist models yielded an accuracy improvement of 4.2% over Baseline-A "
        "with a 2.7x reduction in search time. We did not test a physical robot.",
    )
    rows = [
        (
            "Dock Notes",
            tr(
                "Robots descargan cajas sin detener la cinta",
                "Robots unload boxes without stopping the belt",
            ),
            tr(
                "En una prueba de reparto con IA, un brazo mueve las cajas y otro las ordena por destino.",
                "In an AI delivery trial, one arm lifts each box while a second sorts it by destination.",
            ),
        ),
        (
            "Patch Log",
            tr(
                "Una nueva CLI de programación reproduce errores sin conexión",
                "An open-source CLI replays bugs offline",
            ),
            tr(
                "Cómo uso la CLI con IA: guarda una prueba local con los pasos que provocaron el error.",
                "How I use AI for debugging: the tool saves a local test with the steps that triggered the error.",
            ),
        ),
        (
            "Field Journal",
            tr("Agentes de IA detectan facturas duplicadas", "AI agents flag duplicate invoices"),
            tr(
                "En una prueba local, el agente marcó el 12% de las facturas para revisión manual.",
                "In a local test, the tool flagged 12% of invoices for manual review.",
            ),
        ),
        (
            "Grid Notes",
            tr(
                "Un nuevo mapa de energía solar señala paneles que necesitan revisión",
                "Solar energy map shows which panels need repairs",
            ),
            tr(
                "Una prueba local de IA compara la energía que producen los paneles vecinos para encontrar fallas.",
                "A local AI monitoring tool compares nearby panels to flag unexpected drops in output.",
            ),
        ),
        (
            "Sound Lab",
            tr(
                "Un asistente de voz mejora la transcripción en el tren",
                "A speech recognition tool filters out train noise",
            ),
            tr(
                "El nuevo asistente de IA separa los anuncios de la estación de una conversación en una prueba local.",
                "The local AI tool can separate station announcements from a recorded conversation.",
            ),
        ),
    ]
    items = [study]
    registered = []
    try:
        for i, (source, title, text) in enumerate(rows):
            key = f"fictional_{i}"
            url = f"https://news.invalid/story/{i}"
            spec = feeds.Source(source, url, 1, "news", re.compile(re.escape(url)), tr("es", "en"))
            feeds.SOURCES[key] = feeds.DIGEST[key] = spec
            registered.append(key)
            items.append(
                Item(
                    key, source, "news", now - timedelta(hours=24), url, None, title, text, feed=key
                )
            )
        yield items, Settings(tuple(registered))
    finally:
        for key in registered:
            del feeds.SOURCES[key], feeds.DIGEST[key]
