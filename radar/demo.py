"""Fuente sintética para leer sin red. Ninguna de estas entradas llega al perfil."""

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
