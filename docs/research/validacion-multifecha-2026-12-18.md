# Validación de RAD-30 a RAD-35 en ocho fechas

**Resultado.** Fuera de la [muestra de diseño](recuperacion-2026-12-18.md), la versión 4.3.0 no recuperó investigaciones adicionales. Tampoco agregó duplicados ni desplazó historias. Las dos versiones seleccionaron los mismos 11 hallazgos en el mismo orden dentro de cada edición bilingüe. Dos eran investigaciones. La portada en castellano quedó vacía en los ocho cortes. P1 sigue en pausa.

## Qué se comparó

Reconstruí ocho ediciones parciales con publicaciones reales de octubre y noviembre de 2026. No había ocho copias históricas completas de los 23 canales. Usé ventanas de martes a jueves, sin solapamiento, con cierre a las 23.59 UTC del jueves. Los cortes tienen hasta tres días de entradas, sin arrastre de la semana anterior, votos, lecturas ni inferencia. No representan todo lo que vio un lector en esas fechas.

Para cada ventana consulté la API Atom de arXiv por fecha de envío en cs.AI, cs.RO y cs.LG, en orden descendente y con un máximo de 500 registros. Conservé primeras versiones fechadas con resumen. Sumé las publicaciones de otros canales presentes en el archivo del 18 de diciembre cuya fecha original correspondía a la misma ventana. De las 208 entradas complementarias solo una era de Xataka. Esto limita especialmente las conclusiones sobre la oferta de noticias en español.

Antes de depurar había 3.336 primeras versiones de arXiv. Excluí 86 cuyo mes de identificación no coincidía con la fecha de publicación recibida. Dentro de esas 86, 18 coincidían por identificador, título normalizado o resumen con los archivos del 18 de diciembre. No se contaron dos veces. También comprobé repeticiones entre las ventanas. Quedaron 3.250 registros de arXiv y 208 de otros canales. El origen de las discrepancias de fecha no se pudo determinar.

**Por qué importa la depuración.** El corte bruto del 19 de noviembre daba un aparente acierto con [AutoDP](https://arxiv.org/abs/2612.27689). Su identificador corresponde a diciembre y el mismo trabajo había servido para diseñar la regla. Contarlo inflaría la recuperación independiente. La exclusión fue solo para la evaluación.

## Comparación por hallazgo

Usé el [comparador del proyecto](../../tests/audit_recovery.py) con el motor anterior y el actual sobre las mismas decisiones congeladas en perfiles temporales. Comprobé la igualdad del conjunto de candidatos y de los identificadores seleccionados por idioma y orden. Las cifras de portada son iguales en ambas versiones.

| Cierre | Entradas | Estudios elegibles | Portada ES | Portada EN y bilingüe, cada una | Estudios en bilingüe |
|---|---:|---:|---:|---:|---:|
| 8 oct | 416 | 13 | 0 | 0 | 0 |
| 15 oct | 414 | 13 | 0 | 2 | 0 |
| 22 oct | 416 | 13 | 0 | 2 | 0 |
| 29 oct | 422 | 12 | 0 | 1 | 1 |
| 5 nov | 433 | 16 | 0 | 2 | 0 |
| 12 nov | 445 | 12 | 0 | 1 | 0 |
| 19 nov | 464 | 15 | 0 | 2 | 1 |
| 26 nov | 448 | 12 | 0 | 1 | 0 |
| **Total** | **3.458** | **106** | **0** | **11** | **2** |

De 126 candidatos semanales, 106 eran investigaciones elegibles. En la selección bilingüe observé las salidas de [with_week](../../radar/explore.py) sin cambiar sus decisiones.

| Destino de los estudios | Cantidad |
|---|---:|
| Sin ficha válida ni cita breve admisible | 101 |
| Ficha con plantilla de medición sin titular específico | 2 |
| Debajo del umbral de puntaje | 1 |
| Fuera por cupo | 0 |
| Seleccionados por cita original | 2 |

La proporción de estudios elegibles seleccionados fue del 1,9 % en ambas versiones. No es una medida de recuperación de todos los trabajos útiles. No hay etiquetas independientes para los 106 estudios. Ninguno activó las tres reglas nuevas.

## Calidad de las selecciones

Los 55 pares entre los 11 títulos bilingües no activaron el comparador de similitud. Al revisar títulos y extractos no identifiqué dos historias sobre el mismo suceso. Esto no certifica que las once sean igualmente útiles. Por ejemplo, la nota sobre cómputo a bordo para vehículos autónomos enuncia una necesidad sin cuantificar en el extracto qué mejoró.

Ambos estudios elegidos tenían una cita verificable en el resumen local y ya entraban en 4.2.0. El [trabajo de espectroscopía](https://arxiv.org/abs/2610.40264v1) separa dos condiciones de medición y promedia tres entrenamientos. [Scoliosis5K](https://arxiv.org/abs/2611.26849v1) muestra que una cifra global casi estable puede esconder ganancias y pérdidas por categoría. Este segundo resultado ilustra por qué conviene preservar los efectos adversos. No se replicaron experimentos.

## Omisiones que vale la pena probar

Elegí cinco casos para una prueba exploratoria. En memoria di por superado solo el control de ficha de un estudio por vez. Conservé los demás controles, la lista inicial y el puntaje. La prueba mide si habría lugar para el hallazgo. No valida una redacción ni autoriza publicar una ficha incierta.

| Trabajo | Qué se perdería al simplificar | ¿Entraría? |
|---|---|---|
| [CHAC](https://arxiv.org/abs/2611.25587v1) | Las llamadas al modelo bajan 33,4 % y 64,7 % en dos pruebas de navegación. El éxito cae 0,63 y 10,82 puntos porcentuales, respectivamente. | Sí |
| [ExLabel](https://arxiv.org/abs/2610.39417v1) | El 66,2 % de incidencias resueltas y la ventaja informada del 14,5 % frente a otra selección de datos son medidas distintas. | Sí |
| [RoboField](https://arxiv.org/abs/2611.36161v1) | En simulación, el ahorro de tiempo depende de la tarea y debe leerse junto al error frente a su referencia. | Sí |
| [MessyNav](https://arxiv.org/abs/2611.07417v1) | Conviene separar los ensayos con un robot físico de la evaluación posterior fuera de línea. | No |
| [Reweighting is not Harmless](https://arxiv.org/abs/2611.07258v1) | Una brecha menor entre grupos puede deberse al empeoramiento de uno de ellos. | No |

Ninguna prueba individual desplazó otra noticia. No se midió la combinación de las cinco. Las cifras provienen de los resúmenes recibidos.

## Decisión recomendada

Mantener los umbrales y empezar por comparaciones que vinculen un ahorro con su costo en calidad bajo las mismas condiciones. CHAC es el caso prioritario porque omitir la pérdida de éxito cambiaría la decisión de un lector. Tratar estos cinco ejemplos como material de diseño a partir de ahora. Para evaluar una regla nueva, reservar otras fechas y revisar a ciegas los textos elegidos y descartados. El resultado actual no justifica afirmar que 4.3.0 mejora la cobertura general.
