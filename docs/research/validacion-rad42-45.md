# RAD-42 a RAD-45 · Fidelidad de la evidencia

La versión 4.5.0 conserva completas las 73 citas detectadas en seis cortes independientes. La selección coincide con 4.4.0. Sigue pendiente recuperar más investigaciones útiles en castellano.

## Cambios y comprobaciones

- RAD-42 distingue intervalos de cambios. En el [control conocido de cosecha robótica](https://arxiv.org/abs/2607.13799v1), la ficha conserva el intervalo de éxito del 71,7 % al 88,3 % y el costo promedio de 1,22 segundos adicionales en ambos idiomas. Se verificó aparte de la muestra independiente.
- RAD-43 guarda posiciones y contexto en la decisión versionada. Las afirmaciones estructuradas se derivan de la fuente y su versión. Las decisiones previas siguen siendo legibles.
- RAD-44 conserva varios fragmentos por investigación sin multiplicar tarjetas. Nueve estudios tenían más de uno. Cuatro fragmentos quedaban fuera del extracto de 480 caracteres.
- RAD-45 contrasta las relaciones reconocidas con su cita y evita publicar interpretaciones sin respaldo. En el [estudio de hidráulica](https://arxiv.org/abs/2606.06385v1) el motor se abstuvo de interpretar un intervalo ambiguo.

## Cortes reales independientes

Reconstrucciones parciales de 72 horas hasta las 23:59 UTC. Se usaron 1.893 primeras versiones de arXiv de IA, robótica y aprendizaje automático y 53 publicaciones fechadas de otras fuentes archivadas. Se comprobaron solapamientos por URL normalizada, título y resúmenes largos contra los otros cortes y las validaciones anteriores. La cobertura histórica de los canales es incompleta.

| Corte 2026 | Publicaciones | Investigaciones elegibles | Citas | Portada ES | Portada bilingüe |
|---|---:|---:|---:|---:|---:|
| 21 mayo | 312 | 10 | 11 | 0 | 0 |
| 28 mayo | 306 | 11 | 11 | 0 | 0 |
| 4 junio | 326 | 8 | 10 | 0 | 0 |
| 11 junio | 324 | 11 | 13 | 0 | 1 |
| 18 junio | 350 | 14 | 16 | 0 | 0 |
| 25 junio | 328 | 10 | 12 | 0 | 1 |
| Total | 1.946 | 64 | 73 | 0 | 2 |

Las fichas conservaron 73 de 73 citas originales en cada idioma. Se detectaron medidas en 48 fragmentos y solo dos relaciones estructuradas que pasaron la verificación. La comprobación literal no mide cuántos hallazgos del texto original escaparon al detector ni valida toda la semántica.

Se etiquetaron [30 controles](../../tests/controls_evidence45.csv) antes de ver la selección, los primeros cinco elegibles por URL de cada fecha. Ninguno de los 14 prioritarios ni de los 16 restantes entró en portada. La muestra no es aleatoria. Las dos tarjetas bilingües fueron una convocatoria y [COOPA](https://arxiv.org/abs/2606.27611v1), ambas presentes en 4.4.0. Sin altas, pérdidas ni duplicados nuevos, la precisión de futuras incorporaciones sigue sin medirse. Mantener P1 en pausa y estudiar primero qué relaciones faltan en los 14 prioritarios antes de modificar el ranking.

## Repetición por corte

Usar las capturas originales y el resultado de 4.4.0 del mismo corte. El [auditor](../../tests/audit_preservation.py) copia la base de solo lectura a memoria y aplica el motor común. Las bases y los resultados temporales quedan fuera de Git.

```sh
RADAR_HOME="$(mktemp -d)" .venv/bin/python -m tests.audit_preservation "$CAPTURA" "$CORTE_ISO" --before "$BASE_44" --controls tests/controls_evidence45.csv
```

En la ejecución conjunta se compararon también los identificadores seleccionados en orden por idioma. Pasaron 427 pruebas sin red, Ruff y git diff --check.
