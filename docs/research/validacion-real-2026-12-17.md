# Validación de portada real · 17 de diciembre de 2026

**Decisión recomendada.** Mantener P1 en espera. La edición no se llenó y no mostró repeticiones. Hay señales de omisión por selección editorial y dos errores de interpretación verificables fuera de la portada. Una sola muestra no permite estimar la recuperación general ni declarar resuelto el problema de duplicados.

## Corte y método

Sincronización pública a las 15:39 de Buenos Aires, perfil temporal nuevo, reglas 4.1.0, configuración predeterminada, sin votos, proyectos previos ni inferencia. A las 15:40 se reprodujo la sesión en 80×24 con el mismo archivo sin red en castellano e inglés. La primera consulta restringida falló por red y se descartó ese perfil. La segunda obtuvo respuesta de 23 canales, 10 con avisos. Hubo entradas omitidas, originales parciales y redirecciones no admitidas. La cobertura efectiva fuera del material recibido es desconocida.

Se trazaron las ramas de [with_week](../../radar/explore.py) durante la ejecución, sin cambiar umbrales. Se comparó la selección interactiva con la exportación. Revisión humana de los cinco seleccionados frente al texto local y de una muestra intencional de descartes. Se consultaron originales externos para los casos indicados. Los números cuentan hallazgos, salvo donde se indica registros. Las URL de la muestra se documentan para auditar casos, nunca para ajustar reglas por fuente o marca.

| Etapa | Resultado |
|---|---:|
| Registros locales de todas las fechas | 4.687 |
| Grupos de todas las fechas | 4.315 |
| Registros con fecha de origen en los últimos siete días | 1.289 |
| Grupos representados por esos registros | 1.287 |
| Grupos con fecha editorial dentro de la ventana | 1.276 |
| Rechazados / en seguimiento / noticias semanales / investigaciones elegibles | 755 / 436 / 61 / 24 |

Los 11 grupos de diferencia tienen fechas en los canales pero carecen de una fecha primaria admitida por las reglas. Incluyen [una demostración de robótica de IEEE Spectrum](https://spectrum.ieee.org/ping-pong-humanoid-robot). Conviene distinguir el respaldo de una noticia del de un artículo científico y no promocionar contenido patrocinado por el solo hecho de tener fecha.

## Qué pasó con los 85 candidatos

Primer motivo de salida en cada idioma. Las columnas son dos recorridos de la misma muestra.

| Rama | Castellano | Inglés |
|---|---:|---:|
| Investigación sin ficha publicable | 22 | 22 |
| Investigación con plantilla de medición sin titular específico | 2 | 2 |
| Idioma del canal | 58 | 3 |
| Discusión sin extracto conectado al título | 0 | 21 |
| Puntaje por debajo del mínimo en ese turno | 2 | 33 |
| Similitud / límite de fuente / cupo lleno | 0 / 0 / 0 | 0 / 0 / 0 |
| Mostradas | 1 | 4 |

De las 22 investigaciones sin ficha publicable, 16 quedaron marcadas como inciertas y seis carecían de campos necesarios. El control exige una ficha fundamentada en ambos idiomas. La condición es protectora, pero esta vez dejó fuera toda la investigación elegible. El puntaje mínimo fue 50 para hoy y 55 para días anteriores según Buenos Aires. Las puntuaciones siguientes incluyen los ajustes de diversidad al decidir, antes de sumar la noticia a la portada.

## Lectura de las cinco fichas

| Idioma | Hallazgo y puntaje | Juicio editorial |
|---|---|---|
| ES | [RoboDeploy-0, Xataka](https://www.xataka.com/robotica-e-ia/robots-ia-parecen-cada-vez-capaces-prueba-20-modelos-revela-que-incluso-mejor-falla-mitad-veces) · 57,56 | Del 15 de diciembre. El título se corta en la portada y el resumen describe el propósito. El texto local contiene el mejor resultado físico del 48 %, 20 modelos y 1.000 ensayos físicos frente a 2.000 simulados. La [fuente primaria](https://www.midcentury.xyz/blog/robodeploy-0) confirma el 48 % en hardware. La ficha no recupera las condiciones. |
| EN | [Lovable en móviles](https://techcrunch.com/2026/12/17/lovable-now-lets-you-vibe-code-native-ios-and-android-apps/) · 68,92 | Cambio concreto de capacidad, respaldado por el extracto. |
| EN | [Agentes en simulación](https://developer.nvidia.com/blog/controlling-and-tracing-durable-simulation-agents-with-nvidia-openshell-and-nvidia-nemo-relay/) · 61,06 | Aplicación técnica útil. El extracto concatena dos frases sin separador claro. |
| EN | [Primeros clientes en robótica](https://www.therobotreport.com/how-to-win-your-first-customers-in-robotics/) · 54,04 | Consejos comerciales. Baja prioridad para un lector que busca cambios técnicos. No desplazó directamente a otra noticia por cupo. |
| EN | [Distribución de habilidades mediante OCI](https://developer.nvidia.com/blog/making-agentic-artifact-distribution-more-secure-with-verifiable-oci-packaged-skills/) · 73,22 | De la semana. Tema diferente de la otra nota del mismo proveedor. |

## Omisiones que justifican una prueba editorial

- [WatchYourSTEP](https://arxiv.org/abs/2612.26367) · 1e64b. Ficha incierta. El resumen original compara diseños mecánicos y evalúa reglas con un validador. Hay una diferencia medible con una lista de control. No es evidencia de funcionamiento físico. Probar si un extracto atribuido permite recuperar el hallazgo sin exagerarlo.
- [WikiPDF-VQA](https://arxiv.org/abs/2612.24622) · 1b47c. Plantilla sin titular específico. El paper separa lectura de documentos y recuperación de datos memorizados. La disponibilidad anunciada de código no demuestra replicación.
- [GitHub CLI](https://blog.github.com/changelog/2026-12-16-github-cli-expiring-tokens-by-default-for-new-logins-ga/) · 5a8a7. El cambio para nuevos inicios de sesión quedó en 48,55 de 55. La publicación oficial precisa la versión y el alcance. En castellano se excluyó antes por idioma.
- [Personalización de Copilot](https://blog.github.com/changelog/2026-12-17-sync-your-copilot-customizations-to-the-cloud-with-dotfiles/) · 9b06d. El canal describe cómo llevar personalizaciones a sesiones en la nube. Quedó en 49,35 de 50. [Copilot en Xcode](https://blog.github.com/changelog/2026-12-16-github-copilot-in-xcode-now-in-stable-ga/) obtuvo 49,08 de 55. Son cambios distintos. Evaluación basada en los extractos recibidos.
- [Comparación de agentes](https://www.xataka.com/robotica-e-ia/instinct-dots-muse-cara-a-cara-asi-agentes-ia-que-quieren-hacer-recados-ti) · 4d0dc. Obtuvo 36,06 de 50. El pasaje elegido es genérico. No se puede concluir que la comparación completa sea recuperable con el fragmento local. La otra candidata española de hoy, sobre alertas de ciberataques, obtuvo 42 de 50.
- [Herramienta local para compilar modelos](https://news.ycombinator.com/item?id=50886364) · 3e7a5. Solo había título. Conservar la exclusión mientras falte respaldo. Los 21 casos de comunidad no equivalen a 21 noticias perdidas.

## Validación por mejora

**RAD-14.** Se inspeccionaron los 1.830 pares posibles de las 61 noticias admitidas con el comparador y la protección por condiciones. Ningún par coincidió. Se revisaron nueve pares con dos o más términos distintivos compartidos y las cinco selecciones. Dos pares en el ingreso semanal provenían de canales solapados y cada par quedó agrupado. Al neutralizar solo las protecciones nuevas de la agrupación difusa en una ejecución aislada, los 4.315 grupos fueron idénticos. Esta comparación parcial no reconstruye una versión anterior completa. No hubo un caso positivo que permita medir el beneficio real de RAD-14. Ninguna de las cinco selecciones repite un acontecimiento identificable.

**RAD-15.** Las 17 fichas con marca de cambio comparaban v1 con v1. Se inspeccionaron todas las diferencias de texto y título. Eran equivalencias de LaTeX y Unicode, incluidas letras griegas y acentos. Quince rechazadas y dos en seguimiento, ninguna en portada. Corregir la comparación de presentación sin reescribir evidencia, conservando cambios de cifras, signos y unidades.

**RAD-16 y RAD-17.** Ninguna ficha seleccionada mostró condiciones estructuradas. En los 1.276 hallazgos con fecha editorial se detectaron dos citas. [Fast Monitor, Slow Agent](https://arxiv.org/abs/2612.26338) describe pruebas con videos de simulación y se identificó como tal. En [EgoTrack](https://arxiv.org/abs/2612.25410), la teleoperación se menciona para adaptar el modelo con demostraciones. Esa frase no establece el modo de control de las pruebas posteriores. El candidato estaba rechazado. Es un riesgo del extractor, no una afirmación que se mostrara en portada. En RoboDeploy-0, la frase sobre simulación y robots físicos no activó la regla de ensayo. Verificar el vínculo entre método, evaluación y resultado, incluso en frases contiguas.

**RAD-18.** Ninguno de los 85 títulos activó un consejo de proyecto. En una copia en memoria, cuatro seguimientos de prueba devolvieron tres entradas de Copilot, una de GitHub CLI y ninguna de Granite Switch ni RoboDeploy-0. El primero de los ausentes estaba rechazado. El segundo aparecía en el cuerpo, no en el título. No se alteró el perfil del usuario. El registro de GitHub CLI es recuperable por proyecto, pero sin aviso del cambio de comportamiento.

## Antes de P1

1. Crear regresiones originales para equivalencias tipográficas, entrenamiento frente a ejecución y evaluaciones mixtas. Probar también negaciones y cambios reales de signo, versión y unidad.
2. Evaluar una ficha corta con resultado, alcance y limitación frente a la actual. Mantener el umbral y el límite de diez durante el ensayo. No publicar automáticamente los 24 papers.
3. Repetir sobre varias fechas y un control independiente etiquetado por hallazgo. Contar aciertos, omisiones y repeticiones por etapa, y separar los criterios de utilidad del idioma. No se midió tiempo de lectura, retención ni recuperación global.

El archivo de trabajo y las trazas quedaron fuera del repositorio. Los canales cambian y una sincronización futura no reproducirá este corte. No se modificaron reglas, perfiles personales ni código del producto.
