"""Link already verified measurements to the research task, with literal provenance."""

import re
from dataclasses import dataclass

from .english import local_task
from .i18n import english, tr
from .language import readable


@dataclass(frozen=True)
class Task:
    pattern: str
    action: str
    consequence: str
    application: str


# A task describes the decision being tested, independently of the measurement.
TASKS = {
    "source": Task(
        r"model authorship attribution|(?:identify|identifies|identifying|determine) (?:which model (?:wrote|generated|produced) (?:a |the )?(?:given )?text|the source model of (?:a |the )?(?:given )?text)",
        "identificar qué modelo escribió un texto",
        "Distintos modelos pueden escribir textos muy parecidos. Reconocer el origen se vuelve más difícil cuando cambia la forma de escribir del programa.",
        "Si se pierde el registro de origen de un texto, podría dar una pista sobre qué sistema revisar.",
    ),
    "speech": Task(
        r"(?:automatic )?speech recognition|(?:transcrib(?:e|ing)|transcription of) (?:spoken language|speech|audio|recordings)",
        "pasar la voz a texto",
        "Una transcripción puede sonar natural y aun así cambiar una fecha o un nombre.",
        "Podría orientar la revisión de subtítulos antes de publicarlos.",
    ),
    "translation": Task(
        r"machine translation|(?:translate|translating) (?:documents|sentences|text) (?:from|into|between)",
        "traducir textos",
        "Una frase puede estar bien escrita en el otro idioma y aun así cambiar el sentido del original.",
        "Podría ayudar a decidir qué traducciones revisar primero.",
    ),
    "repair": Task(
        r"automated program repair|(?:repair|fix|fixing|repairing) (?:software bugs|bugs in code|broken code)|code repair",
        "corregir errores en programas",
        "Una corrección puede resolver el problema original y romper otra función.",
        "Podría ayudar a elegir qué cambios probar antes de incorporarlos al programa.",
    ),
    "retrieval": Task(
        r"document retrieval|(?:retriev(?:e|ing)|find) relevant documents",
        "encontrar documentos relevantes",
        "Si una búsqueda deja afuera el documento clave, la respuesta puede parecer completa aun cuando falte evidencia.",
        "Podría ayudar a preparar una lista de fuentes para revisar una afirmación.",
    ),
    "objects": Task(
        r"(?:visual |image )?object detection|detect(?:ing)? objects in (?:images|videos)",
        "detectar objetos en imágenes",
        "En una revisión visual importa tanto lo que se pasa por alto como lo que se marca por error.",
        "Podría orientar una segunda revisión de imágenes difíciles de interpretar.",
    ),
    "review": Task(
        r"(?:scientific |academic )?peer review|ranking (?:scientific )?papers",
        "evaluar trabajos científicos",
        "Dos revisores pueden valorar de manera distinta el mismo trabajo si aplican criterios diferentes.",
        "Podría ayudar a comparar criterios de revisión antes de evaluar nuevos trabajos.",
    ),
    "forecast": Task(
        r"time.series forecasting|forecast(?:ing)? time series",
        "anticipar cómo cambia una medición con el tiempo",
        "Un pronóstico que funciona durante un período estable puede fallar cuando cambia la tendencia.",
        "Podría orientar la elección de un método para anticipar cambios en la demanda.",
    ),
    "design": Task(
        r"(?:icon|image) generation|generat(?:e|ing) (?:images|icons) from text",
        "generar imágenes",
        "Una imagen puede parecer convincente y aun así incumplir lo que se pidió.",
        "Podría ayudar a decidir qué imágenes necesitan una revisión antes de usarlas.",
    ),
    "maintenance": Task(
        r"predictive maintenance|predict(?:ing)? (?:machine|equipment) failures",
        "anticipar fallas en equipos",
        "Revisar una máquina demasiado pronto cuesta tiempo. Esperar demasiado puede interrumpir la producción.",
        "Podría ayudar a decidir qué equipos inspeccionar primero.",
    ),
    "navigation": Task(
        r"web navigation|navigat(?:e|ing) (?:the web|websites)",
        "completar tareas en sitios web",
        "Una acción equivocada al comienzo puede impedir que se complete el resto del trámite.",
        "Podría ayudar a decidir en qué pasos conviene pedir confirmación.",
    ),
    "compact": Task(
        r"(?:model|network|encoder|transformer|llm)[- ]compression|compress(?:ing)? (?:a |the )?(?:model|neural network|language model)s?",
        "reducir el tamaño de un modelo",
        "Un modelo más chico puede entrar en un equipo con poca memoria. También hay que comprobar qué respuestas cambian.",
        "Podría orientar la elección de una versión que funcione en un teléfono.",
    ),
    "edit": Task(
        r"code edit(?:ing|s)?|edit(?:ing)? (?:existing |source )?code|program editing",
        "modificar programas existentes",
        "Cuando una corrección también modifica partes ajenas al problema, resulta más difícil revisarla.",
        "Podría servir para priorizar la revisión de cambios que afectan a muchas partes de un programa.",
    ),
    "training": Task(
        r"efficient (?:llm|model|transformer|language model) training|accelerat(?:e|ing) (?:model |llm )?training|training efficiency",
        "usar menos recursos al entrenar modelos",
        "El costo de repetir un entrenamiento limita cuántas alternativas puede probar un equipo.",
        "Podría ayudar a planificar las pruebas con el tiempo de cálculo disponible.",
    ),
    "long": Task(
        r"long[- ]context (?:reasoning|understanding|llm agents)|long[- ]document (?:understanding|question answering)|reasoning over long documents",
        "relacionar información dispersa en textos largos",
        "Una respuesta puede depender de dos pasajes que están a muchas páginas de distancia.",
        "Podría ayudar a localizar qué partes de un informe conviene leer juntas.",
    ),
    "3d": Task(
        r"3d (?:object |shape |asset )?generat(?:ion|ors?)|generating 3d (?:objects|shapes|assets)",
        "crear objetos en tres dimensiones",
        "Una figura puede verse bien desde un ángulo y tener errores al girarla o al intentar modificar una pieza.",
        "Podría ayudar a elegir qué diseños revisar antes de preparar un prototipo.",
    ),
    "video": Task(
        r"video generation|text.to.video synthesis|generat(?:e|ing) videos?",
        "generar videos",
        "Los objetos tienen que conservar su forma y posición de una imagen a la siguiente para que el movimiento resulte creíble.",
        "Podría orientar la revisión de una secuencia antes de publicarla.",
    ),
    "sound": Task(
        r"text.to.speech|speech synthesis|synthesi[sz]ing speech",
        "convertir texto en voz",
        "Una voz puede sonar natural y aun así pronunciar mal una fecha o saltarse palabras.",
        "Podría ayudar a revisar grabaciones para personas que prefieren escuchar un texto.",
    ),
    "reason": Task(
        r"mathematical reasoning|math(?:ematical)? problem solving|solv(?:e|ing) math(?:ematical)? problems",
        "resolver problemas de matemática",
        "Una respuesta correcta puede ocultar un paso equivocado que fallaría al cambiar los datos.",
        "Podría orientar la revisión de ejercicios resueltos paso a paso.",
    ),
    "manipulate": Task(
        r"robotic manipulation|robot grasping|robotic grasping|robot manipulation",
        "hacer que un robot manipule objetos",
        "Un cambio de posición o de forma puede hacer que el robot pierda el agarre.",
        "Podría servir para decidir con qué objetos probar el robot antes de usarlo fuera del laboratorio.",
    ),
    "classification": Task(
        r"image classification|classify images|classifying images",
        "clasificar imágenes",
        "El porcentaje global de aciertos puede ocultar fallos en las categorías con pocos ejemplos.",
        "Podría ayudar a decidir qué grupos de imágenes revisar a mano.",
    ),
}
PATTERNS = {key: re.compile(r"\b(?:" + task.pattern + r")\b", re.I) for key, task in TASKS.items()}
FOCUS = re.compile(
    r"\b(?:we (?:study|evaluate|address|investigate|introduce|propose|present|focus on|identify|determine|test|develop|compare)|this (?:study|work|paper) (?:studies|addresses|investigates|evaluates|presents)|our (?:goal|task|method|system|model) (?:is|aims|performs))\b",
    re.I,
)
BACKGROUND = re.compile(
    r"\b(?:unlike|rather than|not|never|prior work|previous studies|future|might|could|other tasks|unrelated|excluding|except|beyond|motivat\w*|e\.g)\b",
    re.I,
)
RESOURCE = {
    "runtime": "Tiempo",
    "training time": "Tiempo de entrenamiento",
    "latency": "Espera",
    "energy consumption": "Energía",
    "peak memory": "Memoria",
    "memory": "Memoria",
    "cost": "Costo",
    "throughput": "Volumen de trabajo",
}
QUALITY = {
    "accuracy",
    "pass",
    "error",
    "error rate",
    "success rate",
    "prediction error",
    "distance",
    "solved",
}


def resolve(item, quote):
    """Do not assign a result if the paper describes competing tasks."""
    if re.search(
        r"\b(?:auxiliary|unrelated|secondary|prior work|previous work|baseline (?:model|system) (?:reached|achieved))\b",
        quote,
        re.I,
    ):
        return None
    anchors = {}
    leads = re.split(r"(?<=[.!?])\s+", item.text)[:6]
    for fragment in (quote, item.title, *leads):
        if re.search(
            r"\b(?:we do not|we never|not (?:evaluate|study|test)|outside the scope)\b",
            fragment,
            re.I,
        ) and any(p.search(fragment) for p in PATTERNS.values()):
            return None
        if BACKGROUND.search(fragment):
            continue
        if fragment not in (quote, item.title) and not FOCUS.search(fragment):
            continue
        for key, pattern in PATTERNS.items():
            if pattern.search(fragment):
                anchors.setdefault(key, fragment)
    if len(anchors) == 1:
        return next(iter(anchors.items()))


def contextualize(d, story):
    metric, _, form = story["family"].partition("/")
    if metric not in QUALITY and metric not in RESOURCE:
        return story
    quote = story["evidence"][1]
    resolved = resolve(d.primary, quote)
    if not resolved:
        return story
    key, anchor = resolved
    task = local_task(key, TASKS[key])
    action = task.action
    title = action[0].upper() + action[1:]
    result = story["summary"]
    simple = story["simple"]
    context = story["context"]
    use = story["use"]
    limit = story["limit"]
    if metric in RESOURCE:
        resource = {
            "runtime": "Run time",
            "latency": "Wait time",
            "energy consumption": "Energy",
            "training time": "Training time",
            "peak memory": "Memory",
            "memory": "Memory",
            "cost": "Cost",
            "throughput": "Throughput",
        }[metric]
        title = f"{resource} to {action}" if english() else f"{RESOURCE[metric]} para {action}"
        use = (
            f"This could help estimate the resources needed to {action}."
            if english()
            else f"Podría ayudar a calcular qué recursos hacen falta para {action}."
        )
        limit += tr(
            " La cifra por sí sola no permite evaluar la calidad del resultado.",
            " The figure alone cannot tell us how good the output was.",
        )
    else:
        if metric == "accuracy" and form == "level":
            result = (
                f"The system was right in {story['fact']} of the cases tested. Its task was to {action}."
                if english()
                else f"Al {action}, el sistema acertó en el {story['fact']} de los casos evaluados."
            )
            simple = (
                f"The task was to {action}. The system was right in {story['fact']} of cases."
                if english()
                else f"La tarea era {action}. El sistema acertó en el {story['fact']} de los casos."
            )
            if re.search(r"\b(?:domain|distribution)\b", quote, re.I) and re.search(
                r"\b(?:model )?version(?:s)? (?:change|changed|vary)\b", quote, re.I
            ):
                limit += tr(
                    " En la prueba cambiaron a la vez el tipo de datos y la versión del modelo.",
                    " The data and the model version both changed during the test.",
                )
            if key == "source":
                limit += tr(
                    " El sistema todavía puede equivocarse al identificar el origen de un texto.",
                    " The system can still misidentify who wrote a text.",
                )
        if form in ("level", "pair", "comparison") and metric not in (
            "distance",
            "prediction error",
            "error",
        ):
            context = task.consequence
        use = task.application
    if len(title) > 72 or len(result) > 190:
        return story
    updated = dict(
        story,
        title=title,
        short=title,
        summary=result,
        simple=simple,
        context=context,
        use=use,
        limit=limit,
        task=key,
        evidence=list(dict.fromkeys([*story["evidence"], anchor])),
    )
    return updated if readable(updated) else story


def explain_purpose(d, story):
    """A supported question may help the reader even when the answer is unclear."""
    if d.status not in {"eligible", "weekly"} or not story.get("uncertain") or not d.score:
        return story
    # A decision window can contain a truncated clause. Use the title and
    # explicit purpose statements only, never that fragment, to infer the goal.
    resolved = resolve(d.primary, "")
    if not resolved:
        return story
    key, anchor = resolved
    task = local_task(key, TASKS[key])
    return dict(
        story,
        title=d.primary.title,
        short=task.action[0].upper() + task.action[1:],
        summary=(
            f"The task was to {task.action}. RADAR could not reliably interpret the result."
            if english()
            else f"La tarea es {task.action}. RADAR no pudo interpretar el resultado con suficiente confianza."
        ),
        context=task.consequence,
        purpose_only=True,
        topic_key=key,
        evidence=list(dict.fromkeys([d.primary.title, anchor, *story["evidence"]])),
    )
