# RAD-30 a RAD-35 · Recuperación de investigaciones

El 18 de diciembre, la portada en castellano pasó de cero a tres estudios y la bilingüe de cinco a ocho historias. Se conservaron los cinco hallazgos anteriores y su orden relativo. La mejora se concentra en la fecha usada para diseñar las reglas. En dos cortes independientes de arXiv la selección quedó igual.

## Qué se implementó

- RAD-30 y RAD-31. [El lector de comparaciones](../../radar/results.py) reconoce frases completas dentro del pasaje elegido y el original. Conserva referentes, máximos, promedios, unidades y conjuntos de prueba. Descarta formulaciones ambiguas, negaciones y proyecciones reconocidas.
- RAD-32. Si una prueba de transferencia falla, comunica el resultado desfavorable y mantiene el factor de error contra cada referencia. No promedia factores de productos diferentes.
- RAD-33. Las fichas tienen un titular, la comparación, su utilidad, el alcance y la cita original. La presentación conserva las cifras sin redondearlas. El texto plano permite más de dos líneas para no perder la segunda parte. Las reglas 4.3.0 se aplican en el motor compartido. No cambiaron el máximo de diez, los umbrales de 50 y 55, los votos ni el idioma elegido.
- RAD-34 y RAD-35. [El comparador](../../tests/audit_recovery.py) abre el archivo en modo de solo lectura, lo copia a memoria y mide las diferencias por identificador, incluido cualquier desplazamiento. [Las regresiones sintéticas](../../tests/test_scoped_results.py) cubren límites, atribución, proyecciones y presentación.

## Edición real

Sincronización de las 10.20 de Buenos Aires en un perfil temporal sin votos ni inferencia. Se recibieron 3.912 publicaciones de 23 fuentes. Hubo 11 avisos, entre ellos originales parciales y entradas descartadas. La [captura de diseño](omisiones-2026-12-18.md) tenía 4.756 publicaciones. Para aislar el cambio de reglas comparé 4.2.0 y 4.3.0 sobre las mismas decisiones del nuevo archivo, a las 10.24. No comparé totales entre capturas como si fueran ganancias o pérdidas editoriales.

| Medida | Antes | Después |
|---|---:|---:|
| Candidatos semanales | 87 | 87 |
| Estudios elegibles | 30 | 30 |
| Estudios con ficha completa en ambos idiomas | 1 | 4 |
| Estudios seleccionados | 0 | 3 |
| Portada ES | 0 | 3 |
| Portada EN | 5 | 8 |
| Portada bilingüe | 5 | 8 |

En la selección bilingüe, 26 estudios quedaron fuera por ficha y uno por puntaje. Ninguno quedó fuera por cupo. El comparador no marcó títulos similares en los 28 pares finales. La revisión temática de las ocho historias tampoco mostró un acontecimiento repetido. Las dos noticias de NVIDIA tratan sobre distribución de habilidades y trazabilidad en simulación. El estudio de despliegue mide tiempos distintos de esas dos noticias.

### Contraste con los resúmenes originales

- [AutoDP](https://arxiv.org/abs/2612.27689) · a76cb. El ahorro máximo del 79,3 % se refiere al despliegue frente al proceso manual. La reducción media superior al 26,6 % corresponde a la latencia de inferencia.
- [Simulación de usuarios](https://arxiv.org/abs/2612.27857) · 1c662. En dos productos reservados para evaluación, los errores fueron aproximadamente 16 y 1,8 veces los de las respectivas mejores referencias sin modelos grandes de lenguaje. Es un fallo de transferencia. No implica que el simulador falle en el producto inicial.
- [Reconocimiento de voz](https://arxiv.org/abs/2612.27663) · dcbf4. Con listas de mil entradas, la reducción relativa del error por palabra fue del 10 % en seis conjuntos públicos y del 46 % en pruebas privadas con contactos. La cifra de errores de entidades es otra métrica.

Las tres fichas contienen una frase comprobable en el original. Las cifras son afirmaciones de los autores. No se replicaron los experimentos. La lectura en 80×24 y la salida de texto y JSON se revisaron por separado.

## Controles independientes

Consultas históricas a la API de arXiv en cs.AI, cs.RO y cs.LG. Para cada ventana se pidieron los 500 envíos más recientes y se conservaron primeras versiones fechadas con resumen. Los cortes son a las 23.59 UTC. Se usó el motor de ingreso normal. Son muestras de investigación, no reconstrucciones de las 23 fuentes de esos días.

| Diciembre de 2026 | Originales | Elegibles | ES antes y después | Bilingüe antes y después |
|---|---:|---:|---:|---:|
| 1 al 3 | 432 | 10 | 0 | 1 |
| 8 al 10 | 452 | 12 | 2 | 2 |

No hubo incorporaciones ni desplazamientos en estos controles. El 3 de diciembre la ficha inglesa ya entraba como cita breve. La cobertura de tres patrones concretos no permite inferir mayor recuperación general ni descartar ruido futuro. Conviene medir nuevas fechas antes de generalizar las reglas. P1 sigue en pausa.

## Repetición sobre otra captura

Desde cada versión del motor, usar el mismo archivo temporal congelado, fecha con zona horaria y script. La primera ejecución guarda el informe de referencia. La segunda contrasta los identificadores. El script rechaza fechas o conjuntos de candidatos distintos. No guardar archivos de perfil ni informes con IDs en Git.

```sh
PYTHONPATH=. .venv/bin/python tests/audit_recovery.py "$RADAR_HOME/radar.sqlite3" "$CORTE" > "$RADAR_HOME/antes.json"
PYTHONPATH=. .venv/bin/python tests/audit_recovery.py "$RADAR_HOME/radar.sqlite3" "$CORTE" --before "$RADAR_HOME/antes.json"
```
