"""English copy for supported statements. Keep source spans separate from display text."""

import re

from . import extract

_CAUTION = re.compile(
    r"\b(?:not|cannot|never|unable|failed|may|might|would|could|except|unless|if|allegedly|rumou?red|planned|proposed|only if)\b|n['’]t\b",
    re.I,
)
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Za-z])")


def _plain(text):
    """Expand review jargon only in a software context."""
    return re.sub(r"\bdiffs\b", "code changes", re.sub(r"\bPRs\b", "proposed code changes", text))


def _sentences(text):
    return [
        s
        for s in _SPLIT.split(text[:3000])[:16]
        if s.endswith(".") and len(s) < 390 and "://" not in s and "appeared first on" not in s
    ]


def _example(lines):
    """A worked example is not a claim of real-world deployment."""
    lead = next(
        (
            s
            for s in lines
            if re.search(
                r"\b(?:coding|software) agents? can (?:now )?(?:carry out|run|perform|conduct) (?:those |these )?experiments\b",
                s,
                re.I,
            )
        ),
        None,
    )
    if not lead or _CAUTION.search(lead):
        return
    for sentence in lines:
        match = re.search(
            r"\b(?:a|an) ([a-z]{3,24}[- ](?:planning|scheduling|routing|forecasting|optimization|classification|detection)) example\b",
            sentence,
        )
        if not match or _CAUTION.search(sentence):
            continue
        task = match[1].replace("-", " ")
        actor = "Software agents" if "software agents" in lead.lower() else "Coding agents"
        title = f"{actor} can test different approaches to {task}"
        body = f"In a {task} example, an agent tests several strategies."
        if re.search(r"results to (?:decide|choose) what to try next", lead):
            body += " Each result guides what it tries next."
        proof = [lead, sentence]
        reuse = next(
            (
                s
                for s in lines
                if re.search(
                    r"\b(?:the agent|an agent) (?:writes|creates|develops|builds) a reusable (?:\w+ )?program\b",
                    s,
                    re.I,
                )
                and not _CAUTION.search(s)
            ),
            None,
        )
        if reuse:
            body += " The agent writes a program that can be reused."
            proof.append(reuse)
        return title, body, proof


def _rollout(lines):
    for sentence in lines:
        m = re.fullmatch(
            r"([A-Z][\w .&-]{1,32}) is making (?:the |its )?(?:new )?([\w .-]{3,40}) available to users in ([\w .,&-]{3,100})\.",
            sentence,
        )
        if not m or _CAUTION.search(sentence):
            continue
        vendor, product, places = m.groups()
        regions = re.split(r", (?:and )?| and ", places)
        if len(regions) > 2:
            if not all(re.fullmatch(r"(?:the )?[A-Z][\w.]+(?: [A-Z][\w.]+)*", x) for x in regions):
                continue
            where = f"{len(regions)} markets"
        else:
            where = places
        return (
            f"{vendor} rolls out its {product} in {where}",
            f"Users in {places} are getting access to the {product}.",
            [sentence],
        )


def _software(title, lines):
    """Use an explicit action, not an unqualified claim about speed or cost."""
    match = re.fullmatch(
        r"([\w.-]{2,22}) [–—-] (Review|Manage|Track|Browse|Search|Compare|Work through) (.{3,90})",
        title,
    )
    if match and not _CAUTION.search(title):
        name, verb, obj = match.groups()
        if re.search(r"\b(?:PRs|commits|code|pull requests)\b", obj):
            obj = re.sub(r" faster in .*$", "", obj)
            obj = _plain(re.sub(r"\b([A-Z][\w.-]+) PRs\b", r"proposed changes on \1", obj))
            action = "review" if verb == "Work through" else verb.lower()
            title = f"{name} lets you {action} {obj}"
            for s in lines:
                if s.startswith("You can ") and not _CAUTION.search(s):
                    body = (
                        _plain(s)
                        .replace("in inline threads", "in comments next to the code")
                        .replace("incrementally", "one at a time")
                    )
                    supported = next(
                        (p for p in lines if re.fullmatch(r"Available for [\w ,.-]+\.", p)), None
                    )
                    if supported:
                        return title, body + " " + supported, [s, supported]
                    return title, body, [s]
    for s in lines:
        if _CAUTION.search(s):
            continue
        m = re.search(
            r"\b([A-Z][\w.-]+) runs\b.{0,70}\bto chain (?:dependent )?(?:tool )?calls\b", s
        )
        if (
            m
            and "tool" in s
            and "model" in s
            and "program" in s
            and "Instead of returning to the model" in s
        ):
            product = m[1]
            body = "The model writes a short program to run several tools in sequence."
            if "filter" in s and "only the final result" in s:
                body += " The program filters the output and sends back just the final result."
            preview = next(
                (x for x in lines if "public preview" in x and not _CAUTION.search(x)), None
            )
            if preview:
                body += " The feature is in public preview."
            return (
                f"{product} can chain tools without asking the model at every step",
                body,
                [s] + ([preview] if preview else []),
            )
        m = re.match(
            r"([\w.-]+(?: [\w.-]+)?) uses (?:an? )?[\w-]+ format to describe (?:a sequence of )?actions",
            s,
        )
        if (
            m
            and "website" in s
            and "recording a video" in s
            and re.search(r"\bagents?\b", title, re.I)
        ):
            name = m[1]
            return (
                f"Agents can use {name} to record browser demos",
                "An agent can write a list of actions to perform on a website. The tool records a video as it follows those steps.",
                [s],
            )
    return None


def _project(title):
    """Turn an imperative product tagline into a grammatical headline."""
    m = re.fullmatch(r"([\w.-]+(?: [\w.-]+)?)\s+[–—-]\s+(.+)", title)
    if not m or _CAUTION.search(title):
        return title
    name, tag = m.groups()
    if re.match(
        r"^(?:Build|Track|Edit|Make|Read|Create|Save|Compare|View|Run|Monitor|Record|Watch|Share|Find|Use|See|Write|Test|Review|Check|Text|Call|Draw|Browse|Send|Get|Search|Manage|Open|Control|Sync|Keep|Turn)\s+",
        tag,
    ):
        result = f"{name} lets you {tag[0].lower() + tag[1:]}"
    elif re.match(r"^[Aa]n? [a-zA-Z]", tag):
        result = f"{name} is {tag[0].lower() + tag[1:]}"
    else:
        return title
    return result if len(result) <= 72 else title


def _lead(item, info, lines):
    """Prefer a self-contained action over a preface or a navigation prompt."""
    current = info["summary"]
    if _CAUTION.search(current) or re.search(
        r"\b(?:preview|only|limited|paid|requires?|beta|except)\b|\d", current, re.I
    ):
        return
    subject = set(re.findall(r"\b[A-Za-z][\w-]{3,}\b", item.title.lower()))

    def weight(s):
        if (
            len(s) > 250
            or len(s) < 36
            or re.search(
                r"^(?:We |I |Today |It |This |These |They |The post |See |Read |Learn |In this |So |Hi )",
                s,
            )
        ):
            return -1
        action = re.search(
            r"\b(?:lets|can|allows|helps|supports|saves|reduces|tracks|runs|adds|sends|turns|moves|shows|creates|records|automates|enables|detects|uses|opens|compares)\b",
            s,
            re.I,
        )
        match = subject.intersection(re.findall(r"\b[\w-]+\b", s.lower()))
        return min(3, len(match)) + 2 if action and match else 0

    best = max(lines, key=weight, default="")
    if weight(best) >= 3 and weight(best) > weight(current) and not _CAUTION.search(best):
        info.update(summary=best, evidence=[item.title, best])


def _operations(info):
    """Turn paired warehouse tasks into verbs without implying a productivity gain."""
    quote = info["summary"]
    if quote not in info["evidence"] or _CAUTION.search(quote):
        return
    match = re.fullmatch(
        r"(At [^,.;:—]{2,55}, )?(identical |Identical )?"
        r"(mobile manipulators|robots|robotic arms) (?:are handling|perform|handle) both "
        r"([a-z ]+) and ([a-z ]+)(?:—(?:delivering|creating|offering) a "
        r"(?:flexible|versatile|scalable) [a-z ]{2,32})?\.",
        quote,
    )
    if not match:
        return

    def action(task):
        loading = re.fullmatch(r"(truck|trailer|container|pallet) (loading|unloading)", task)
        if loading:
            verb = "load" if loading[2] == "loading" else "unload"
            return f"{verb} {loading[1]}s"
        return {
            "palletization": "stack goods on pallets",
            "depalletization": "remove goods from pallets",
            "order picking": "pick items for orders",
            "package sorting": "sort packages",
        }.get(task)

    first, second = action(match[4]), action(match[5])
    if first and second:
        subject = "mobile robots with arms" if match[3] == "mobile manipulators" else match[3]
        sentence = f"{match[1] or ''}{(match[2] or '').lower()}{subject} {first} and {second}."
        info["summary"] = sentence[0].upper() + sentence[1:]
        if match[1] and re.search(r"\brobots\b", info["title"], re.I):
            place = match[1][3:-2]
            place = re.sub(r"[’']s (?:facility|warehouse|plant)$", "", place)
            headline = f"Robots {first} and {second} at {place}"
            if len(headline) <= 72:
                info["title"] = info["headline"] = headline


def edit(item, info):
    title = info["title"]
    info["title"] = info["headline"] = _project(title)
    if info["evidence"] == [item.title]:
        m = re.fullmatch(
            r"(A (?:robot|device|tool|system|machine)) that (?:physically )?(operate|move|lift|carry|sort|inspect|control|monitor|test|read|write|record) (.{2,45})",
            title,
        )
        if m and not _CAUTION.search(title):
            info["title"] = info["headline"] = f"{m[1]} designed to {m[2]} {m[3]}"
        return info
    if extract._REVERSAL.search(item.text[:1200]) or _CAUTION.search(title):
        extract.refine(item, info)
        extract.context_window(item, info)
        return extract.guard(item, info)
    lines = _sentences(item.text)
    result = _example(lines)
    if not result and info.get("task"):
        # Keep the worked example instead of a later, unrelated product mention.
        extract.context_window(item, info)
        return extract.guard(item, info)
    result = result or _rollout(lines) or _software(title, lines)
    if result:
        head, summary, proof = result
        if len(head) <= 74 and all(s in item.text for s in proof):
            info.update(title=head, headline=head, summary=summary, evidence=[item.title, *proof])
    elif (
        title.startswith("Why ") and " challenge for " in title and " requires " in info["summary"]
    ):
        parts = re.fullmatch(r"Why ([\w -]+) is (?:a|an) [\w -]+ challenge for ([\w -]+)", title)
        if parts:
            head = f"Why {parts[1]} is difficult for {parts[2]}"
            info.update(title=head, headline=head)
            # Preserve the comparison verbatim when the rest is a generic conclusion.
            clause = info["summary"].partition(", making it ")[0]
            if (
                " than " in clause
                and not _CAUTION.search(info["summary"])
                and clause != info["summary"]
                and clause in item.text
            ):
                info["summary"] = clause + "."

    else:
        _lead(item, info, lines)
        extract.refine(item, info)
        extract.headline(item, info)
        _operations(info)
    extract.context_window(item, info)
    return extract.guard(item, info)
