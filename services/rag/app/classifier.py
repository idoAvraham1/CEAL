"""Skill classifier: problem text → skills.yaml key (or unknown).

Hybrid strategy:
  1. Fast deterministic RULES (high-confidence keyword hits).
  2. If still unknown and an LLM is configured, ask the model to pick ONLY from
     the allowed skill keys (+ unknown), then normalize via shared.skills.

Injectable ``llm_fn`` keeps unit tests offline.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from shared.llm import get_judge_model, llm_configured
from shared.skills import (
    UNKNOWN_SKILL,
    normalize_skill,
    primary_skill_keys,
    skill_keys,
)

log = logging.getLogger("rag.classifier")

# Ordered rules — first match wins. Keep specific patterns above broad ones.
_RULES: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"discount|% ?off|sale price|markup|increase by|decrease by|percent (increase|decrease)", re.I), "percent_change"),
    (re.compile(r"percent|percentage|% of|%", re.I), "percent_of_number"),
    (re.compile(r"numerator|denominator|fraction|\d\s*/\s*\d", re.I), "fraction_operations"),
    (re.compile(r"long division|divide .* remainder|remainder", re.I), "long_division"),
    (re.compile(r"order of operations|pemdas|bodmas", re.I), "order_of_operations"),
    (re.compile(r"similar triangle|corresponding sides|similarity", re.I), "similar_triangles"),
    (re.compile(r"square root|sqrt|radical|√", re.I), "square_roots"),
    (re.compile(r"slope|y-intercept|y\s*=\s*mx|linear function|graph.*line", re.I), "linear_functions_and_graphs"),
    (re.compile(r"simplify\s+\d*[a-z]\b|like terms|algebraic expression|combine .*terms", re.I), "algebraic_expressions"),
    (re.compile(r"angle|triangle.*degrees|degrees.*triangle", re.I), "angles_and_triangles"),
    (re.compile(
        r"solve\s+.*\bx\b|=|equation|solve for|"
        r"\bx\b.*(?:more|less|together|in total|sum is)|"
        r"(?:together|in total|sum)\b.*\d+.*\b(?:how many|find)|"
        r"how many .*\b(?:shelf|box|basket|books?|pencils?|balls?)\b",
        re.I,
    ), "linear_equations_one_variable"),
    (re.compile(r"\bdecimals?\b|decimal places", re.I), "decimal_operations"),
    (re.compile(r"ratio|proportion|per unit|unit rate|\brate\b", re.I), "ratio_and_proportion"),
    (re.compile(r"area|perimeter", re.I), "perimeter_and_area"),
    (re.compile(r"hypotenuse|right triangle|pythagoras|pythagorean", re.I), "pythagorean_theorem"),
    (re.compile(r"mean|median|mode|average|\brange\b", re.I), "statistics_measures"),
    (re.compile(r"probability|chance|likelihood|dice|\bdie\b|spinner", re.I), "basic_probability"),
    (re.compile(r"exponent|power of|squared|cubed|\^", re.I), "exponents_and_powers"),
    (re.compile(r"negative|integer|minus .*minus|directed", re.I), "negative_numbers"),
    (re.compile(r"gcd|gcf|hcf|lcm|least common multiple|greatest common", re.I), "gcd_lcm"),
    (re.compile(r"circle|circumference|radius|diameter", re.I), "circle_geometry"),
]


@dataclass
class ClassifyResult:
    skill: str
    confidence: float
    method: str  # rules | llm | unknown


def classify_with_rules(text: str) -> ClassifyResult:
    for pattern, key in _RULES:
        if pattern.search(text):
            skill = normalize_skill(key)
            if skill != UNKNOWN_SKILL:
                return ClassifyResult(skill=skill, confidence=0.85, method="rules")
    return ClassifyResult(skill=UNKNOWN_SKILL, confidence=0.2, method="unknown")


def _allowed_keys_prompt() -> str:
    # Prefer primary scope in the prompt, but allow any taxonomy key.
    primary = primary_skill_keys()
    all_keys = skill_keys()
    lines = ["PRIMARY (prefer these when applicable):"]
    lines.extend(f"  - {k}" for k in primary)
    extra = [k for k in all_keys if k not in primary]
    if extra:
        lines.append("OTHER valid keys:")
        lines.extend(f"  - {k}" for k in extra)
    lines.append(f"  - {UNKNOWN_SKILL}")
    return "\n".join(lines)


def _parse_llm_json(content: str) -> Optional[dict]:
    content = content.strip().strip("`")
    if content.lower().startswith("json"):
        content = content[4:].lstrip()
    start, end = content.find("{"), content.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(content[start : end + 1])
    except json.JSONDecodeError:
        return None


def classify_with_llm(
    text: str,
    *,
    llm_fn: Optional[Callable[[str, str], str]] = None,
) -> Optional[ClassifyResult]:
    """Return a ClassifyResult from the LLM, or None on failure / no config."""
    system = (
        "You classify Israeli middle-school math homework problems for CEAL. "
        "Reply with ONLY compact JSON: "
        '{"skill": "<key>", "confidence": <0..1>}. '
        "Choose exactly one skill key from the allowed list, or "
        f'"{UNKNOWN_SKILL}" if it is not math / not classifiable. '
        "Do not solve the problem.\n\nAllowed keys:\n"
        + _allowed_keys_prompt()
    )
    user = f"PROBLEM:\n{text}"

    try:
        if llm_fn is not None:
            raw = llm_fn(system, user)
        else:
            if not llm_configured():
                return None
            model = get_judge_model(temperature=0.0)
            resp = model.invoke([("system", system), ("user", user)])
            raw = getattr(resp, "content", str(resp))
        data = _parse_llm_json(str(raw))
        if not data:
            return None
        skill = normalize_skill(str(data.get("skill", UNKNOWN_SKILL)))
        conf = float(data.get("confidence", 0.7))
        conf = max(0.0, min(1.0, conf))
        method = "llm" if skill != UNKNOWN_SKILL else "unknown"
        return ClassifyResult(skill=skill, confidence=conf, method=method)
    except Exception as exc:  # pragma: no cover
        log.warning("skill LLM classify failed: %s", exc)
        return None


def classify_skill(
    text: str,
    *,
    llm_fn: Optional[Callable[[str, str], str]] = None,
    prefer_llm: bool = False,
) -> ClassifyResult:
    """Classify ``text`` into a skills.yaml key.

    Default: rules first; LLM only if rules return unknown (and LLM available).
    ``prefer_llm=True`` tries LLM first, then falls back to rules.
    """
    text = (text or "").strip()
    if not text:
        return ClassifyResult(skill=UNKNOWN_SKILL, confidence=0.0, method="unknown")

    if prefer_llm:
        llm_result = classify_with_llm(text, llm_fn=llm_fn)
        if llm_result is not None and llm_result.skill != UNKNOWN_SKILL:
            return llm_result

    rules = classify_with_rules(text)
    if rules.skill != UNKNOWN_SKILL:
        return rules

    llm_result = classify_with_llm(text, llm_fn=llm_fn)
    if llm_result is not None:
        return llm_result

    return rules
