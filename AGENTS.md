# Trabajo en RADAR

- RADAR_MASTER_v2.md reemplaza la v1. Conservá perfiles y versiones de las decisiones mediante migraciones. Nunca incluyas bases, cachés, secretos ni entornos en Git.
- Mantené el mismo motor base en producción, demo y evaluación. Agregá regresiones originales antes de ajustar reglas. Nunca uses marcas, dominios o respuestas del control como excepciones.
- Separá los datos etiquetados del producto. Compará por hallazgo, diferenciando filtro y cupo. No promuevas un modo por ahorro sin comprobar fidelidad y recuperación.
- Probá sin red con `.venv/bin/python -m unittest discover` y `.venv/bin/ruff check .`. Usá un RADAR_HOME temporal para la comprobación real. Identificá dobles, datos reales y mediciones desconocidas.
- No instales tareas persistentes ni modifiques el shell del usuario. Cualquier inferencia requiere configuración local explícita.
