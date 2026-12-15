# Arquitectura local

![Arquitectura de RADAR al 13 de diciembre de 2026](arquitectura-radar.svg)

[Ver el flujo de una noticia desde la fuente hasta la portada](flujo-portada.svg)

Paquete Python sin dependencias de ejecución externas. Un proceso de terminal, una base por perfil y ninguna infraestructura propia.

- `feeds` descarga en paralelo por canal con HTTPS, verificación de IP pública y TLS, rutas permitidas, redirecciones restringidas y límites de bytes y tiempo. Solo sigue hasta dos originales recientes por laboratorio. Un 304 exige validador y copia. `sync` protege la actualización con un bloqueo de archivo, guarda salud y datos juntos y respeta esperas tras fallos. Con caché vencida inicia una única ejecución transitoria de sync.
- `core` normaliza fechas, URLs e identificadores. `editorial` agrupa y aplica los filtros y el orden compartidos. `evaluate` entra por acá antes de cargar reloj, configuración o perfil. Las versiones del archivo pueden tener orden de llegada conocido. El evaluador usa solo los metadatos entregados.
- `archive` usa SQLite WAL, migraciones con user_version y transacciones breves para reservar lugares y votos. La versión 1 conserva publicaciones y decisiones históricas, fuentes, ranuras y reacciones. La 2 añade las cachés de evaluación y pasajes, auditoría de inferencia y diferencias con la base. Se compara el contenido recibido y se reutilizan evaluaciones intactas. Con cambios se vuelve a agrupar el archivo para reconocer ecos antiguos. El costo de agrupar crece con el historial.
- `inference` usa huellas de identidad, contenido limpio de la primaria, reglas y versión de extracción. La etapa, modelo, revisión configurada, puerto y límites de contexto separan revisiones y redacciones. Los votos, las fechas de consulta y los ecos secundarios no cambian la huella. Un cambio en cualquier parte del texto primario puede invalidar por precaución. Los antecedentes locales solo aparecen en el diagnóstico.
- Una reserva SQLite por huella y etapa evita duplicar llamadas. Se recupera una reserva interrumpida tras 125 segundos al intentar reservar de nuevo. Hay 10 minutos de espera por etapa tras errores. Las reservas fallidas cuentan en el presupuesto. Si se cierra la aplicación durante la redacción en segundo plano puede quedar el original sin síntesis. Reabrir un lugar ya fijado no dispara otra llamada.
- `language` solo consulta 127.0.0.1 mediante /api/show y /api/generate, sin proxy, redirecciones ni descarga. Rechaza metadatos remotos. La revisión previa al orden puede demorar hasta la espera configurada. `reader` usa termios, restaura el teclado al salir y mantiene estable la lista.
- La estimación de entrada usa bytes UTF-8 del pedido más margen. No es un tokenizador. Se omite el pedido si excede el límite, en lugar de cortar comparaciones. Los contadores observados son prompt_eval_count y eval_count, sin agregar de nuevo el razonamiento. Los intentos sin ambos contadores quedan sin medición.

La migración 4 añade `ranking`. Al fijar cada lugar se registran la puntuación base, la diferencia de revisión, la afinidad y los temas que influyeron. Las ediciones anteriores conservan su orden sin inventar valores históricos. El perfil se recalcula desde los votos vigentes al asignar vacantes. La preferencia no se envía al modelo ni invalida sus cachés.
