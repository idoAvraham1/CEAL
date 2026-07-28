"""Local anti-spoil self-check used by the graph to decide on regeneration.

Same idea as the guardrails deterministic output audit (numeric-giveaway +
explicit reveal), kept local so the session can self-correct BEFORE the
authoritative guardrails gate runs in n8n. Progressive-hint intent is defined
in ``shared/anti_spoil_policy.md`` (also injected into hints generation).
Deterministic, offline.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Set, Tuple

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


def soft_repair_hints(
    hints: List[dict],
    skill: str,
) -> List[dict]:
    """Replace kid-facing hint texts with safe, non-spoiling fallbacks.

    Used when anti-spoil still fails after max regens. Does not touch
    parent_answer / solution_steps.
    """
    safe = [
        f"Restate what the problem asks and which {skill} idea applies.",
        "Name the first step of the method without computing the final answer.",
        "Carry out that first step carefully, then check whether the result feels reasonable.",
    ]
    out: List[dict] = []
    for i, h in enumerate(hints):
        text = safe[min(i, len(safe) - 1)]
        out.append({
            "level": h.get("level", i + 1),
            "text": text,
            "targets_mistake": bool(h.get("targets_mistake", False)),
        })
    return out


def format_revision_notes(
    reason: Optional[str],
    findings: List[Any],
) -> str:
    """Turn revision / spoil findings into a prompt block for the hint LLM."""
    if not findings and not reason:
        return "(none)"
    lines: List[str] = []
    if reason:
        lines.append(f"Reason: {reason}")
    for f in findings:
        if isinstance(f, dict):
            where = f.get("where") or ""
            msg = f.get("message") or ""
            rule = f.get("rule") or ""
            # Avoid duplicating "hint[2]: hint[2]: …" when message already has where.
            if where and msg.lower().startswith(str(where).lower()):
                bit = " — ".join(p for p in (rule, msg) if p)
            else:
                bit = " — ".join(p for p in (where, rule, msg) if p)
            if bit:
                lines.append(f"- {bit}")
        else:
            s = str(f).strip()
            if s:
                lines.append(f"- {s}")
    return "\n".join(lines) if lines else "(none)"
