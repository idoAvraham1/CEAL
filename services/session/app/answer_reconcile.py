"""Reconcile parent_answer with the conclusion of solution_steps.

LLMs often write a correct worked solution then fill ``parent_answer`` with a
wrong short value (or the reverse). The FE unlocks ``parent_answer``, so we
treat an extractable final value from the last step as source of truth when
it conflicts with ``parent_answer``.

Deterministic, offline — no extra LLM call.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

_NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?(?:\s*/\s*-?\d[\d,]*(?:\.\d+)?)?")

_MARKER_PATTERNS = (
    re.compile(r"(?i)final\s+answer\s*[:=]\s*(.+)$"),
    re.compile(r"(?i)(?:the\s+)?(?:final\s+)?answer\s+is\s+(.+)$"),
    re.compile(r"(?i)therefore\s*[,:]?\s*(.+)$"),
    re.compile(r"(?i)so\s*,?\s*(?:the\s+)?(?:area|result|answer)\s+is\s+(.+)$"),
)

_UNIT_RE = re.compile(
    r"^(cm²|cm2|m²|m2|mm²|km²|square\s+c(?:m|entimet(?:er|re)s?)|"
    r"sq\.?\s*cm|years?|meters?|metres?|cm|m)\b",
    re.I,
)

# RHS that still needs evaluating (not a terminal value).
_UNEVALUATED_RE = re.compile(r"[×*÷+()]")

# Lone variable names are never the unlocked answer ("16 = x" → not "x").
_BARE_VAR_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]?$")

_FINAL_VALUE_RE = re.compile(
    r"^-?\d[\d,]*(?:\.\d+)?(?:\s*/\s*-?\d[\d,]*(?:\.\d+)?)?"
    r"(?:\s+(?:cm²|cm2|m²|m2|mm²|km²|square\s+c(?:m|entimet(?:er|re)s?)"
    r"|sq\.?\s*cm|years?|meters?|metres?|cm|m))*"
    r"$",
    re.I,
)

# ``16 = x`` / ``so 16 = x`` at end of a step → the number is the answer.
_NUM_EQ_VAR_RE = re.compile(
    r"(?i)(-?\d[\d,]*(?:\.\d+)?(?:\s*/\s*-?\d[\d,]*(?:\.\d+)?)?)"
    r"\s*=\s*[A-Za-z]\b\s*[.;]?$"
)

# ``x = 16`` / ``x = 16 years`` at end of a step.
_VAR_EQ_NUM_RE = re.compile(
    r"(?i)\b[A-Za-z]\s*=\s*"
    r"(-?\d[\d,]*(?:\.\d+)?(?:\s*/\s*-?\d[\d,]*(?:\.\d+)?)?"
    r"(?:\s+(?:cm²|cm2|m²|years?|cm|m))?)"
    r"\s*[.;]?$"
)


def _canon_number(raw: str) -> str:
    s = raw.replace(",", "").replace(" ", "")
    try:
        f = float(s)
    except ValueError:
        return s
    return str(int(f)) if f.is_integer() else ("%f" % f).rstrip("0").rstrip(".")


def primary_number(text: str) -> Optional[str]:
    """First numeric token in text (canonical), or None."""
    m = _NUM_RE.search(text or "")
    if not m:
        return None
    return _canon_number(m.group())


def _rhs_is_final_value(rhs: str) -> bool:
    """True when RHS is an evaluated answer, not an open expression."""
    s = (rhs or "").strip().rstrip(".;,").strip()
    if not s:
        return False
    if _BARE_VAR_RE.match(s):
        return False
    if _FINAL_VALUE_RE.match(s):
        return True
    # Short non-expression text that still contains a digit (not a lone letter).
    if len(s) <= 32 and not _UNEVALUATED_RE.search(s) and primary_number(s):
        return True
    return False


def _clean_answer_token(raw: str) -> str:
    raw = (raw or "").strip().rstrip(".;,").strip()
    if not raw or not _rhs_is_final_value(raw):
        return ""
    m = _NUM_RE.match(raw)
    if m:
        num = _canon_number(m.group())
        rest = raw[m.end() :].strip()
        um = _UNIT_RE.match(rest)
        if um:
            return f"{num} {um.group(1).strip()}"
        return num
    if len(raw) <= 64 and primary_number(raw):
        return raw
    return ""


def extract_final_from_steps(solution_steps: List[str]) -> Optional[str]:
    """Pull the evaluated final value from the last non-empty step, if any."""
    steps = [str(s).strip() for s in (solution_steps or []) if str(s).strip()]
    if not steps:
        return None
    last = steps[-1]

    for pat in _MARKER_PATTERNS:
        m = pat.search(last)
        if m:
            cleaned = _clean_answer_token(m.group(1))
            if cleaned:
                return cleaned

    # ``16 = x`` → 16 (do this before generic last-equals, which would pick ``x``).
    m = _NUM_EQ_VAR_RE.search(last)
    if m:
        return _canon_number(m.group(1))

    # ``x = 16`` / ``so x = 16`` → 16
    m = _VAR_EQ_NUM_RE.search(last)
    if m:
        return _clean_answer_token(m.group(1)) or _canon_number(m.group(1))

    # Last ``= <rhs>`` in the last step (handles ``5 × 7 = 35 cm²``).
    eqs = list(re.finditer(r"=\s*([^;=]+)", last))
    for m in reversed(eqs):
        cleaned = _clean_answer_token(m.group(1))
        if cleaned:
            return cleaned
    return None


def answers_conflict(parent_answer: str, extracted: str) -> bool:
    """True when both sides have a comparable value and they disagree."""
    parent = (parent_answer or "").strip()
    extracted = (extracted or "").strip()
    if not parent or not extracted:
        return False
    p_num = primary_number(parent)
    e_num = primary_number(extracted)
    if p_num and e_num:
        return p_num != e_num
    # Never replace a numeric parent with a non-numeric extract (e.g. "x").
    if p_num and not e_num:
        return False
    if e_num and not p_num:
        return True
    return re.sub(r"\s+", " ", parent.lower()) != re.sub(r"\s+", " ", extracted.lower())


def reconcile_parent_answer(
    parent_answer: str,
    solution_steps: List[str],
) -> Tuple[str, bool]:
    """Return ``(parent_answer, corrected)``.

    If the last step yields an extractable final value that conflicts with
    ``parent_answer`` (or parent is empty), prefer the extracted value.
    """
    steps = [str(s).strip() for s in (solution_steps or []) if str(s).strip()]
    extracted = extract_final_from_steps(steps)
    if not extracted:
        return (parent_answer or "").strip(), False

    parent = (parent_answer or "").strip()
    if not parent:
        return extracted, True
    if answers_conflict(parent, extracted):
        return extracted, True
    return parent, False


_FLIP_RE = re.compile(
    r"(?i)\b("
    r"incorrect|is wrong|not valid|not the (?:case|answer)|"
    r"but we need to verify|wait,? check|however,?\s+we|"
    r"is not valid"
    r")\b"
)

_CORRECTIVE_TAIL_RE = re.compile(
    r"(?i)(?:"
    r"correct(?:\s+is)?\s*:\s*|"
    r"instead(?:[,:]|\s+we|\s+the)\s*|"
    r"hence[,:]?\s*|"
    r"so the correct[^.]*?(?:is|:)\s*"
    r")(.+)$"
)


def _trim_flipflop_step(step: str) -> Optional[str]:
    """Keep a linear conclusion from a wrong-then-correct monologue step."""
    text = (step or "").strip()
    if not text:
        return None
    if not _FLIP_RE.search(text):
        return text

    m = _CORRECTIVE_TAIL_RE.search(text)
    if m:
        tail = m.group(1).strip().rstrip(".;").strip()
        if tail and (extract_final_from_steps([tail]) or primary_number(tail)):
            if tail[0].islower():
                tail = tail[0].upper() + tail[1:]
            return tail

    # Last semicolon/period clause that evaluates cleanly.
    clauses = re.split(r"[;]", text)
    for clause in reversed(clauses):
        clause = clause.strip()
        if extract_final_from_steps([clause]) and not _FLIP_RE.search(clause):
            return clause
    return None


def clean_solution_steps(solution_steps: List[str]) -> List[str]:
    """Drop or trim flip-flop / self-correction monologue in parent steps."""
    cleaned: List[str] = []
    for raw in solution_steps or []:
        step = _trim_flipflop_step(str(raw))
        if step:
            cleaned.append(step)
    return cleaned
