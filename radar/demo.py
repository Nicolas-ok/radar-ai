"""Fuente sintética para leer sin red. Ninguna de estas entradas llega al perfil."""

from datetime import datetime, timedelta

from .core import Item


def entries(now: datetime) -> list[Item]:
    rows = [
        (
            "Red del Litoral",
            "lab",
            "Una red neuronal anticipó crecidas con 6 horas de margen",
            "El aviso pasó de 2 a 6 horas con la misma tasa de falsas alarmas. "
            "Probamos una red neuronal para predecir crecidas en 38 estaciones fluviales "
            "frente al método hidrológico anterior. Publicamos datos y protocolo. "
            "No se evaluaron ríos de montaña.",
        ),
        (
            "Taller Sur",
            "preprint",
            "Un robot separó vidrio sin frenar la cinta de reciclaje",
            "Los errores de clasificación bajaron del 21% al 5% a igual velocidad. "
            "Evaluamos un robot con visión por computadora en 3 plantas de reciclaje. "
            "En una prueba ciega con 6400 botellas comparamos el sistema con el "
            "clasificador óptico anterior. No probamos vidrio opaco.",
        ),
        (
            "Grupo Horizonte",
            "journal",
            "Un modelo de voz funcionó con 1 GB de memoria",
            "El consumo de memoria cayó de 8 a 1 GB sin perder precisión. "
            "En una prueba con 40 teléfonos, evaluamos una red neuronal para transcribir "
            "voz frente al modelo anterior. Publicamos el código y el protocolo. "
            "Solo se evaluó audio grabado en interiores.",
        ),
        (
            "Boletín local",
            "news",
            "Nuevos avisos de inundaciones",
            "Un diario resume el trabajo de la red de estaciones fluviales.",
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
