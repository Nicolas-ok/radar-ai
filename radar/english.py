"""English copy for the same measurements and tasks as the Spanish edition.

The keys are extraction categories, never paper identifiers. Patterns, units
accepted by the parser and all evidence stay with the shared extractor.
"""

from dataclasses import replace

from .i18n import english

METRICS = {
    "success rate": (
        "Task completion rate",
        "How often did the system finish the task?",
        "A task counts only if the system reaches the required outcome.",
        "This could help decide which tasks to delegate and which to supervise.",
    ),
    "accuracy": (
        "Accuracy",
        "How often was the system right?",
        "High overall accuracy can hide frequent mistakes in rare cases.",
        "This could help identify cases that still need human review.",
    ),
    "missed defects": (
        "The share of missed defects",
        "How many defects went unnoticed?",
        "A missed defect can reach a customer.",
        "This could guide decisions about which products to inspect by hand.",
    ),
    "error rate": (
        "The error rate",
        "How often was the system wrong?",
        "How often an error happens tells us little about the harm it can cause.",
        "This could help estimate how many results need correcting.",
    ),
    "error": (
        "Error",
        "How did the error change?",
        "A smaller error puts the result closer to the reference. A reduction in error does not tell us how often the system was right.",
        "This could help decide which method to try on new data.",
    ),
    "prediction error": (
        "Prediction error",
        "How far off were the predictions?",
        "This measures the gap between a prediction and what happened. A smaller gap means a closer prediction.",
        "It could help compare forecasts for the same task.",
    ),
    "training time": (
        "Training time",
        "How long did training take?",
        "Teams need to set aside that time each time they train a model from scratch.",
        "This could help schedule model updates.",
    ),
    "latency": (
        "Response time",
        "How long did users wait for an answer?",
        "Delays add up when each step has to wait for the previous answer.",
        "This could help assess whether a system can keep up with a conversation.",
    ),
    "runtime": (
        "Run time",
        "How long did the task take?",
        "Time per task limits how much work a team can finish in a day.",
        "This could help estimate how long a batch of similar tasks would take.",
    ),
    "memory": (
        "Memory use",
        "How much memory did the system need?",
        "If a program runs out of memory, the device may slow down or stop the task.",
        "This could help choose a device to run the program.",
    ),
    "peak memory": (
        "Peak memory use",
        "How much memory did the system need at its peak?",
        "Even a short spike can exceed a device's capacity despite low average use.",
        "This could help choose a device with enough memory.",
    ),
    "energy consumption": (
        "Energy use",
        "How much energy did the system use?",
        "Small differences add up when a calculation runs many times.",
        "This could help estimate how much work a battery charge can support.",
    ),
    "cost": (
        "Cost",
        "How much did the task cost?",
        "When a task runs repeatedly, the cost difference adds up with each run.",
        "This could help budget for recurring tasks.",
    ),
    "throughput": (
        "Work completed per unit of time",
        "How much work fit into the same time?",
        "A queue forms when requests arrive faster than the system can process them.",
        "This could help estimate how many devices a batch of requests requires.",
    ),
    "wins": (
        "Wins",
        "How many tests did the model win?",
        "Counting wins shows how often an advantage held up.",
        "It could help choose methods to compare on your own data.",
    ),
    "pass": (
        "The share of tests passed",
        "How many tests did the system pass?",
        "The result depends on what each attempt must achieve to pass.",
        "It could help identify cases that still fall short.",
    ),
    "solved": (
        "The share of problems solved",
        "How many problems did it solve?",
        "Solving more problems with the same resources makes better use of computing time.",
        "This could help divide limited computing time among difficult problems.",
    ),
    "token_time": (
        "Time per piece of text",
        "How long did each part of the answer take?",
        "Language models write in small chunks. The delay adds up in longer answers.",
        "It could guide the choice of a system that writes as someone reads.",
    ),
    "missed": (
        "The share of missed cases",
        "How many cases did the system miss?",
        "This counts cases the system should have caught but missed. It excludes false alarms.",
        "This could guide a review of cases the system misses.",
    ),
    "distance": (
        "Average error",
        "How far were the estimates from the actual values?",
        "The test measures how far each estimate falls above or below the actual value, then averages those distances.",
        "This could help compare estimates for the same task.",
    ),
    "per-query token usage": (
        "Text chunks per query",
        "How much text did each query use?",
        "The system splits text into chunks that can be shorter than a word.",
        "This could help estimate charges for services that bill by the chunk.",
    ),
}
METRICS["peak gpu memory"] = ("Peak graphics memory use", *METRICS["peak memory"][1:])
METRICS["inference cost"] = (
    "Cost per model run",
    "How much did it cost to run the model?",
    *METRICS["cost"][2:],
)


def measurement(key, original):
    if not english():
        return original
    key = {
        "total cost": "cost",
        "peak memory consumption": "peak memory",
        "memory usage": "memory",
        "inference latency": "latency",
        "execution time": "runtime",
    }.get(key, key)
    name, question, meaning, use = METRICS[key]
    return replace(original, name=name, question=question, meaning=meaning, use=use)


TASKS = {
    "source": (
        "identify which model wrote a text",
        "Different models can produce similar writing. Attribution gets harder as their style changes.",
        "This could help decide which system to check when a text loses its source record.",
    ),
    "speech": (
        "turn speech into text",
        "A transcript can sound natural and still get a date or name wrong.",
        "This could help editors check subtitles before publication.",
    ),
    "translation": (
        "translate text",
        "A fluent translation can still change the original meaning.",
        "It could help decide which translations need review first.",
    ),
    "repair": (
        "fix software bugs",
        "A fix can solve one problem and break another feature.",
        "This could help decide which changes to test before merging them.",
    ),
    "retrieval": (
        "find relevant documents",
        "A search can miss a key document and still produce an answer that looks complete.",
        "It could help build a list of sources to check a claim.",
    ),
    "objects": (
        "detect objects in images",
        "Both missed objects and false alarms matter in a visual inspection.",
        "It could help prioritize a second look at ambiguous images.",
    ),
    "review": (
        "review scientific papers",
        "Two reviewers may judge the same paper differently if they use different criteria.",
        "It could help compare standards before reviewing new papers.",
    ),
    "forecast": (
        "forecast changes over time",
        "A forecast that works in stable conditions can fail when a trend changes.",
        "It could help choose a way to predict shifts in demand.",
    ),
    "design": (
        "generate images",
        "A convincing image can still miss part of the request.",
        "It could help decide which images to review before use.",
    ),
    "maintenance": (
        "predict equipment failures",
        "Checking too early wastes time. Waiting too long can halt production.",
        "This could help prioritize equipment inspections.",
    ),
    "navigation": (
        "complete tasks on websites",
        "A wrong first step can block the rest of a process.",
        "This could help decide when to ask for confirmation.",
    ),
    "compact": (
        "shrink a model",
        "A smaller model may fit on a device with little memory. Its answers may also change.",
        "It could help choose a version that runs on a phone.",
    ),
    "edit": (
        "modify existing software",
        "Changes outside the original problem make a fix harder to review.",
        "It could help prioritize reviews of changes that affect many parts of a program.",
    ),
    "training": (
        "use fewer resources to train models",
        "Training costs limit how many alternatives a team can test.",
        "It could help plan experiments around available computing time.",
    ),
    "long": (
        "connect facts across long documents",
        "An answer can depend on passages many pages apart.",
        "This could help identify sections of a report to read together.",
    ),
    "3d": (
        "create 3D objects",
        "A design can look right from one angle but reveal errors when rotated or edited.",
        "It could guide design reviews before building a prototype.",
    ),
    "video": (
        "generate video",
        "Objects must move consistently from one frame to the next for motion to look real.",
        "It could help review footage before publication.",
    ),
    "sound": (
        "turn text into speech",
        "A natural voice can still misread a date or skip words.",
        "This could guide reviews of audio versions of written material.",
    ),
    "reason": (
        "solve math problems",
        "A correct answer can hide a faulty step that would fail with different numbers.",
        "It could help check worked examples step by step.",
    ),
    "manipulate": (
        "teach a robot to handle objects",
        "A change in position or shape can make a robot lose its grip.",
        "This could guide the choice of test objects before using a robot outside the lab.",
    ),
    "classification": (
        "classify images",
        "Overall accuracy can hide failures in categories with few examples.",
        "This could help decide which groups of images to review by hand.",
    ),
}


def local_task(key, original):
    if not english():
        return original
    action, consequence, application = TASKS[key]
    return replace(original, action=action, consequence=consequence, application=application)
