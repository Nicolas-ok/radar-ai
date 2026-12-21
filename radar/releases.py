"""Evidence of newly announced code in successive arXiv abstracts."""

import re

_REPO = re.compile(
    r"(?:^|[.!?]\s+|\n)(?:(?:our |the )?(?:source )?code"
    r"(?: (?:is |has been )?(?:now )?(?:publicly )?(?:available|released|open[- ]sourced))?"
    r"|we (?:have )?(?:open[- ]sourced|release[d]?) (?:our |the )?(?:source )?code)"
    r"(?: (?:at|on|here))?\s*:?\s*"
    r"(https://(?:github|gitlab)\.com/[\w-]+/[\w-]+(?:[.][\w-]+)*)/?(?=[.,;)]?(?:\s|$))",
    re.I | re.ASCII,
)


_PLANNED = re.compile(
    r"(?:^|[.!?]\s+|\n)(?:(?:our |the )?(?:source )?code will be (?:made )?"
    r"(?:publicly )?(?:available|released|open[- ]sourced)|we will release (?:our |the )?"
    r"(?:source )?code)\b",
    re.I | re.ASCII,
)


def planned(item):
    return item.feed in {"arxiv", "arxiv_apps"} and bool(_PLANNED.search(item.text))


def announced(item):
    if item.feed in {"arxiv", "arxiv_apps"} and item.work_id:
        match = _REPO.search(item.text)
        if match:
            return match[1]
    return ""


def new_code(previous, current, members):
    url = announced(current)
    if not url or previous.work_id != current.work_id:
        return ""
    if not all(re.fullmatch(r"v\d{1,8}", p.version) for p in (previous, current)):
        return ""
    if int(previous.version[1:]) >= int(current.version[1:]):
        return ""
    for p in members:
        if p.work_id == current.work_id and p.version != current.version:
            if url.lower() in p.text.lower() or announced(p):
                return ""
    return url
