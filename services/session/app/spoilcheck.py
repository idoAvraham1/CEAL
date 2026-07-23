"""Local anti-spoil self-check used by the graph to decide on regeneration.

Same idea as the guardrails output audit (numeric-giveaway + explicit reveal),
kept local so the session can self-correct BEFORE the authoritative guardrails
output gate runs in n8n. Deterministic, offline.
"""

from __future__ import annotations

import re
from typing import List, Set, Tuple

_NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_REVEAL = [r"the (final )?answer is", r"the (final )?(result|solution) is",
           r"\banswer\s*[:=]", r"\bequals\b", r"\btherefore\b"]


def _canon(raw: str) -> str:
    s = raw.replace(",", "")
    try:
        f = float(s)
    except ValueError:
        return s
    return str(int(f)) if f.is_integer() else ("%f" % f).rstrip("0").rstrip(".")


def _numbers(text: str) -> Set[str]:
    return {_canon(m.group()) for m in _NUM_RE.finditer(text)}


def _standalone(token: str, text: str) -> bool:
    pat = r"(?<![\d.])" + re.escape(token) + r"(?!\d)(?!\.\d)"
    return re.search(pat, text.replace(",", "")) is not None


def self_check(problem_text: str, hints: List[str], twin_texts: List[str],
               parent_answer: str) -> Tuple[bool, List[str]]:
    """Return (passed, findings). Fails if an answer value or explicit reveal
    leaks into any hint or twin problem statement."""
    problem_nums = _numbers(problem_text)
    answer_nums = _numbers(parent_answer)
    giveaways = {n for n in answer_nums if n not in problem_nums}
    findings: List[str] = []

    for label, segments in (("hint", hints), ("twin", twin_texts)):
        for i, seg in enumerate(segments, 1):
            leaked = [g for g in giveaways if _standalone(g, seg)]
            reveal = any(re.search(p, seg, re.IGNORECASE) for p in _REVEAL)
            if leaked:
                findings.append(f"{label}[{i}] leaks answer value {leaked}")
            elif reveal and any(_standalone(a, seg) for a in answer_nums):
                findings.append(f"{label}[{i}] explicitly reveals the answer")
    # textual answer leak (no numeric giveaway)
    pa = parent_answer.strip().lower()
    if not giveaways and len(pa) > 8:
        for i, h in enumerate(hints, 1):
            if pa in h.lower():
                findings.append(f"hint[{i}] repeats the parent answer verbatim")

    return (len(findings) == 0, findings)
