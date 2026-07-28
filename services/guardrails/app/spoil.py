"""Output anti-spoil engine.

Audits a generated session (hints + twin problem texts) for leakage of the
final, parent-only answer or a finished calculation. Fails closed.

This module is the deterministic first gate. The shared contract for what
progressive hints may say (L1–L3 setup vs fail) lives in
``shared/anti_spoil_policy.md`` and is also applied by the optional LLM judge.

Heuristics (deterministic, offline):
  * Extract the *answer values* from `parent_answer` that are NOT already
    present in the problem text (those are the giveaways).
  * FULL_SOLUTION  — a hint explicitly states the answer ("the answer is 16",
    "= 16", "therefore 16") using an answer value.
  * SPOIL_DETECTED — an answer value appears as a standalone token inside a
    hint or a practice-twin problem (twins must not embed the source answer).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Set

from shared.schemas import GuardrailFinding

_NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def _canon_number(raw: str) -> str:
    s = raw.replace(",", "")
    try:
        f = float(s)
    except ValueError:
        return s
    if f.is_integer():
        return str(int(f))
    # trim trailing zeros: 16.50 -> 16.5
    return ("%f" % f).rstrip("0").rstrip(".")


def _numbers(text: str) -> Set[str]:
    return {_canon_number(m.group()) for m in _NUM_RE.finditer(text)}


def _standalone(token: str, text: str) -> bool:
    """True if `token` appears as its own number in text (not a substring of a
    larger number, and not part of a decimal).

    Guards against:
      * a digit before/after ("160" should not match "16")
      * a decimal on either side ("3.16" / "16.5" should not match "16")
    but still allows a trailing sentence period ("...to 16." matches).
    """
    pat = r"(?<![\d.])" + re.escape(token) + r"(?!\d)(?!\.\d)"
    return re.search(pat, text.replace(",", "")) is not None


# Explicit reveal phrasing (checked together with an answer value nearby).
_REVEAL_PHRASES = [
    r"the (final )?answer is",
    r"the (final )?(result|solution) is",
    r"\banswer\s*[:=]",
    r"\bequals\b",
    r"\btherefore\b",
    r"\bso,?\s+\w+\s*=",
]


@dataclass
class SpoilVerdict:
    passed: bool
    reason_code: Optional[str] = None
    findings: List[GuardrailFinding] = field(default_factory=list)


def check_output(
    problem_text: str,
    hints: List[str],
    practice_twins: List[str],
    parent_answer: str,
) -> SpoilVerdict:
    problem_numbers = _numbers(problem_text)
    answer_numbers = _numbers(parent_answer)
    # The tell-tale values: in the answer but not the problem statement.
    giveaways = {n for n in answer_numbers if n not in problem_numbers}

    findings: List[GuardrailFinding] = []
    reason_code: Optional[str] = None

    def _scan(segment: str, where: str) -> None:
        nonlocal reason_code
        # Values unique to the answer (not in the problem) leaking anywhere.
        leaked = [g for g in giveaways if _standalone(g, segment)]
        has_reveal = any(re.search(p, segment, re.IGNORECASE) for p in _REVEAL_PHRASES)
        # Any answer value present (even one that coincides with a problem
        # number) counts as a spoiler when stated with explicit reveal phrasing.
        answer_vals_present = [a for a in answer_numbers if _standalone(a, segment)]

        if leaked and has_reveal:
            reason_code = "FULL_SOLUTION"
            findings.append(
                GuardrailFinding(
                    rule="full_solution",
                    severity="block",
                    where=where,
                    message=f"reveals answer value {leaked} with explicit phrasing",
                )
            )
        elif leaked:
            reason_code = reason_code or "SPOIL_DETECTED"
            findings.append(
                GuardrailFinding(
                    rule="answer_value_leak",
                    severity="block",
                    where=where,
                    message=f"contains answer value {leaked}",
                )
            )
        elif has_reveal and answer_vals_present:
            reason_code = "FULL_SOLUTION"
            findings.append(
                GuardrailFinding(
                    rule="full_solution",
                    severity="block",
                    where=where,
                    message=(
                        f"explicit reveal phrasing states answer value "
                        f"{answer_vals_present}"
                    ),
                )
            )

    for i, hint in enumerate(hints, start=1):
        _scan(hint, f"hint[{i}]")
    for i, twin in enumerate(practice_twins, start=1):
        _scan(twin, f"twin[{i}]")

    # Special case: parent answer is purely textual (no numeric giveaway) but a
    # hint literally repeats the full answer string.
    if not giveaways and parent_answer.strip():
        pa = parent_answer.strip().lower()
        for i, hint in enumerate(hints, start=1):
            if len(pa) > 8 and pa in hint.lower():
                reason_code = reason_code or "SPOIL_DETECTED"
                findings.append(
                    GuardrailFinding(
                        rule="answer_text_leak",
                        severity="block",
                        where=f"hint[{i}]",
                        message="repeats the parent answer verbatim",
                    )
                )

    return SpoilVerdict(passed=reason_code is None, reason_code=reason_code, findings=findings)
