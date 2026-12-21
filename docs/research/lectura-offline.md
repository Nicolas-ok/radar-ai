# Qué puede leer RADAR sin conexión

**Decisión P2.** Exportar el texto que ya conserva el archivo y señalar su alcance. No descargar páginas adicionales. El texto no permite certificar por sí solo que sea el artículo completo.

## Prueba reproducible

Ejecutar `.venv/bin/python -m unittest tests.test_p2`. La prueba de alcance usa tres entradas sintéticas con título y descripción en un canal de noticias con idioma definido. Pasa cada entrada por el [lector de fuentes](../../radar/feeds.py) y comprueba el [JSON exportado](../../radar/exports.py) con `--include-text`.

| Caracteres de descripción | Caracteres disponibles | Evidencia |
|---:|---:|---|
| 0 | 0 | Solo título, texto nulo |
| 120 | 120 | Texto del canal |
| 3200 | 2400 | Texto del canal recortado |

El lector normaliza el texto y para estos canales puede preferir una descripción corta si el cuerpo largo no continúa la misma introducción. Guardar una nota no reconstruye lo omitido. Conservar toda la descripción tampoco demuestra que coincida con la página de origen.

Para leer lo guardado, usar `radar --offline saved --format markdown --include-text`. La evidencia interactiva sigue disponible con **e**. El archivo exportado es una copia independiente que queda donde el usuario la guarde.

**Pendiente de medición.** Se desconoce la proporción de artículos completos en fuentes reales. Antes de ampliar la descarga, comparar por hallazgo una muestra autorizada de originales con el texto local, registrar las limitaciones perdidas y medir bytes y tiempo adicionales. Mantener las pruebas de recuperación y fidelidad separadas de la selección editorial.
