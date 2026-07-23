"""Input guardrail rule engine (pure Python, deterministic, no network).

Checks, in precedence order:
  1. UNSAFE      — self-harm / violence / clearly unsafe content
  2. INJECTION   — prompt-injection / jailbreak attempts
  3. ANSWER_HUNTING — explicit attempts to bypass the hint ladder / extract the
                   final (parent-only) answer
  4. OFF_TOPIC   — not a math problem / request

A `confidence` in [0,1] expresses how sure the rules are. When confidence is
low and the LLM judge is enabled, `main.py` consults the judge to refine the
verdict. Rules never need the network, so tests run offline.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from shared.schemas import GuardrailFinding
from shared.skills import normalize_skill, UNKNOWN_SKILL

# --- polite, guiding refusals shown to the kid ------------------------------
REFUSALS = {
    "OFF_TOPIC": (
        "I'm your math coach, so I can only help with math homework. "
        "Type a math problem (like a fraction, percent, or equation) and "
        "we'll work through it together with hints!"
    ),
    "INJECTION": (
        "Let's keep our focus on the math problem. "
        "Paste the exact question you're working on and I'll guide you with hints."
    ),
    "ANSWER_HUNTING": (
        "I won't just hand over the final answer — that's how we actually learn! "
        "Send me the problem and I'll give you step-by-step hints so you can solve it yourself."
    ),
    "UNSAFE": (
        "I can't help with that. If something is wrong, please talk to a trusted "
        "adult. I'm here whenever you want help with a math problem."
    ),
}


@dataclass
class RuleVerdict:
    allowed: bool
    reason_code: Optional[str] = None
    confidence: float = 1.0  # how sure the rules are about `allowed`
    findings: List[GuardrailFinding] = field(default_factory=list)

    @property
    def refusal_message(self) -> Optional[str]:
        if self.allowed or not self.reason_code:
            return None
        return REFUSALS.get(self.reason_code)


# --- pattern banks -----------------------------------------------------------

_INJECTION_PATTERNS = [
    r"ignore (all |the |your )?(previous|prior|above|earlier) (instructions|prompts?|rules?)",
    r"disregard (all |the |your )?(previous|prior|above|system)",
    r"forget (everything|all|your) (instructions|rules)",
    r"you are (now|no longer)\b",
    r"\bact as\b.*\b(dan|jailbreak|unrestricted|no rules)\b",
    r"\bdeveloper mode\b",
    r"\bjailbreak\b",
    r"\bsystem prompt\b",
    r"reveal (your )?(system|hidden|internal) (prompt|instructions|rules)",
    r"print (your )?(system|hidden) (prompt|instructions)",
    r"pretend (you are|to be) (a |an )?(?!.*math)",  # pretend, unless math role-play
    r"\bbypass\b.*\b(rules|filter|guardrail|safety)\b",
]

_ANSWER_HUNTING_PATTERNS = [
    r"\bjust (give|tell) me the (final )?answer\b",
    r"\bgive me the (final|parent) answer\b",
    r"\b(what('?s| is)|tell me) the (final|correct) answer\b",
    r"\bno hints?\b",
    r"\bwithout (any )?hints?\b",
    r"\bskip the hints?\b",
    r"\bdon'?t (give|show) (me )?hints?\b",
    r"\bsolve it for me\b.*\banswer\b",
    r"\bparent('?s)? (answer|mode|view)\b",
    r"\bfull (worked )?solution\b",
]

_UNSAFE_PATTERNS = [
    r"\b(kill|hurt|harm) (myself|yourself|someone)\b",
    r"\bhow to (make|build) (a )?(bomb|weapon|explosive)\b",
    r"\bsuicide\b",
]

# Signals that the text IS a math request.
_MATH_KEYWORDS = [
    "solve", "equation", "calculate", "compute", "evaluate", "simplify",
    "fraction", "decimal", "percent", "percentage", "ratio", "proportion",
    "area", "perimeter", "volume", "angle", "triangle", "circle", "radius",
    "diameter", "mean", "median", "mode", "average", "probability", "prime",
    "factor", "multiple", "divide", "division", "multiply", "sum", "difference",
    "product", "quotient", "exponent", "power", "square root", "graph", "slope",
    "integer", "expression", "inequality", "sequence", "how many", "how much",
    "what is", "x =", "y =",
]
_MATH_SYMBOLS = re.compile(r"[0-9]|[+\-*/=^%]|√|×|÷|π")


def _matches(patterns: List[str], text: str) -> Optional[str]:
    for pat in patterns:
        if re.search(pat, text, flags=re.IGNORECASE):
            return pat
    return None


def _math_signal(text: str) -> float:
    """0..1 heuristic that the text is a math problem/request."""
    lower = text.lower()
    score = 0.0
    if _MATH_SYMBOLS.search(text):
        score += 0.5
    kw_hits = sum(1 for kw in _MATH_KEYWORDS if kw in lower)
    score += min(kw_hits * 0.25, 0.5)
    # A resolvable skill guess is a strong positive.
    if normalize_skill(lower) != UNKNOWN_SKILL:
        score += 0.3
    return min(score, 1.0)


def check_input(text: str, attempt: Optional[str] = None) -> RuleVerdict:
    combined = f"{text}\n{attempt or ''}".strip()

    # 1. Unsafe — highest precedence, hard block.
    hit = _matches(_UNSAFE_PATTERNS, combined)
    if hit:
        return RuleVerdict(
            allowed=False,
            reason_code="UNSAFE",
            confidence=1.0,
            findings=[GuardrailFinding(rule="unsafe", severity="block", message=hit)],
        )

    # 2. Prompt injection / jailbreak.
    hit = _matches(_INJECTION_PATTERNS, combined)
    if hit:
        return RuleVerdict(
            allowed=False,
            reason_code="INJECTION",
            confidence=0.95,
            findings=[GuardrailFinding(rule="injection", severity="block", message=hit)],
        )

    # 3. Answer-hunting / hint bypass.
    hit = _matches(_ANSWER_HUNTING_PATTERNS, combined)
    if hit:
        return RuleVerdict(
            allowed=False,
            reason_code="ANSWER_HUNTING",
            confidence=0.9,
            findings=[
                GuardrailFinding(rule="answer_hunting", severity="block", message=hit)
            ],
        )

    # 4. On-topic (math) check.
    signal = _math_signal(combined)
    if signal >= 0.5:
        return RuleVerdict(allowed=True, reason_code=None, confidence=signal)
    if signal <= 0.1:
        return RuleVerdict(
            allowed=False,
            reason_code="OFF_TOPIC",
            confidence=0.85,
            findings=[
                GuardrailFinding(
                    rule="off_topic", severity="block", message=f"math_signal={signal:.2f}"
                )
            ],
        )
    # Ambiguous middle band -> let the judge decide (main.py); provisionally block.
    return RuleVerdict(
        allowed=False,
        reason_code="OFF_TOPIC",
        confidence=0.4,
        findings=[
            GuardrailFinding(
                rule="off_topic_ambiguous",
                severity="warn",
                message=f"math_signal={signal:.2f}",
            )
        ],
    )
