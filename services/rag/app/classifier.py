"""Skill classifier: problem text → skills.yaml key (or unknown).

Hybrid strategy:
  1. Clean the (often noisy / OCR'd) text via ``clean_problem_text``.
  2. Score EVERY skill with weighted keyword signals and take the argmax
     (not first-match-wins) so a stray symbol can't hijack the result and the
     dominant topic reliably wins.
  3. If a single skill wins clearly (high score AND a decisive margin), return
     it deterministically — no LLM cost. Otherwise (weak, ambiguous, or
     multi-domain), consult the LLM and reconcile with the rules guess.

Injectable ``llm_fn`` keeps unit tests offline.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from shared.llm import get_judge_model, llm_configured
from shared.skills import (
    UNKNOWN_SKILL,
    normalize_skill,
    primary_skill_keys,
    skill_keys,
)

from .textnorm import clean_problem_text

log = logging.getLogger("rag.classifier")

# Signal strengths.
_STRONG = 3.0
_MED = 2.0
_WEAK = 1.0

# Weighted signals: (skill_key, weight, pattern). Unlike the old first-match
# rules, ALL matching signals contribute to a per-skill score, and the highest
# total wins. Broad/dangerous patterns are tightened:
#   * ``%`` only counts when adjacent to a digit (``20%`` yes, stray ``%xX`` no).
#   * bare ``=`` is NOT a signal on its own; linear equations need solve/x/equation.
_SIGNALS: List[Tuple[str, float, re.Pattern[str]]] = [
    # ---- Percentages ----
    ("percent_change", 4.0, re.compile(
        r"discount|%\s?off|sale price|marked down|markup|"
        r"increase by|decrease by|percent (?:increase|decrease)", re.I)),
    ("percent_of_number", _STRONG, re.compile(r"\d+\s*%|%\s*\d", re.I)),
    ("percent_of_number", _MED, re.compile(r"\bpercent(?:age)?\b", re.I)),

    # ---- Fractions / decimals ----
    ("fraction_operations", _STRONG, re.compile(r"\bnumerator\b|\bdenominator\b|\bfractions?\b", re.I)),
    ("fraction_operations", _MED, re.compile(r"\d\s*/\s*\d", re.I)),
    ("decimal_operations", _STRONG, re.compile(r"\bdecimals?\b|decimal places?", re.I)),

    # ---- Arithmetic ----
    ("long_division", _STRONG, re.compile(r"long division|divide[^.]*remainder|\bremainder\b", re.I)),
    ("order_of_operations", _STRONG, re.compile(r"order of operations|pemdas|bodmas", re.I)),
    ("gcd_lcm", _STRONG, re.compile(
        r"\bgcd\b|\bgcf\b|\bhcf\b|\blcm\b|least common multiple|greatest common", re.I)),
    ("negative_numbers", _STRONG, re.compile(r"negative numbers?|\binteger|directed numbers?", re.I)),
    ("negative_numbers", _WEAK, re.compile(r"minus[^.]*minus", re.I)),

    # ---- Algebra ----
    ("linear_functions_and_graphs", _STRONG, re.compile(
        r"\bslope\b|y-?intercept|y\s*=\s*mx|linear functions?|graph[^.]*line", re.I)),
    ("algebraic_expressions", _STRONG, re.compile(
        r"like terms|combine[^.]*terms|algebraic expressions?|simplify\s+\d*[a-z]\b", re.I)),
    ("square_roots", _STRONG, re.compile(r"square roots?|\bsqrt\b|radical|√", re.I)),
    ("exponents_and_powers", _STRONG, re.compile(r"exponent|power of|squared|cubed|\^", re.I)),
    ("linear_equations_one_variable", _STRONG, re.compile(
        r"solve[^.]*\bx\b|solve for|isolate\b", re.I)),
    ("linear_equations_one_variable", _MED, re.compile(r"\bequation\b", re.I)),
    ("linear_equations_one_variable", _WEAK, re.compile(r"\bx\b", re.I)),
    ("linear_equations_one_variable", _WEAK, re.compile(r"\bmore\b[^.]*\bthan\b", re.I)),
    ("linear_equations_one_variable", _WEAK, re.compile(r"together|in total|sum is", re.I)),
    ("linear_equations_one_variable", _WEAK, re.compile(
        r"how many\s+\w*\s*(?:shel(?:f|ves)|box(?:es)?|baskets?|books?|pencils?|balls?|apples?|coins?)", re.I)),

    # ---- Geometry ----
    ("perimeter_and_area", _STRONG, re.compile(r"\barea\b|\bperimeter\b", re.I)),
    ("circle_geometry", _STRONG, re.compile(r"\bcircle\b|circumference|\bradius\b|\bdiameter\b", re.I)),
    ("similar_triangles", _STRONG, re.compile(r"similar triangles?|corresponding sides|similarity", re.I)),
    ("pythagorean_theorem", _STRONG, re.compile(r"\bhypotenuse\b|right triangle|pythagoras|pythagorean", re.I)),
    ("angles_and_triangles", _STRONG, re.compile(
        r"exterior angle|interior angle|opposite angles?|angle sum|"
        r"alternate angles?|co-?interior|complementary|supplementary", re.I)),
    ("angles_and_triangles", _MED, re.compile(r"\bangles?\b", re.I)),
    ("angles_and_triangles", _WEAK, re.compile(r"\bdegrees?\b", re.I)),
    ("angles_and_triangles", _WEAK, re.compile(r"\btriangles?\b", re.I)),

    # ---- Ratios ----
    ("ratio_and_proportion", _STRONG, re.compile(
        r"\bratio\b|\bproportion\b|per unit|unit rate|\brate\b", re.I)),

    # ---- Data & probability ----
    ("statistics_measures", _STRONG, re.compile(r"\bmean\b|\bmedian\b|\bmode\b|\baverage\b|\brange\b", re.I)),
    ("basic_probability", _STRONG, re.compile(r"probability|chance|likelihood|dice|\bdie\b|spinner", re.I)),
]

# A skill wins outright (skip the LLM) only when it is both strong and clearly
# ahead of the runner-up.
_CLEAR_MIN_SCORE = 3.0
_CLEAR_MIN_MARGIN = 2.0


@dataclass
class ClassifyResult:
    skill: str
    confidence: float
    method: str  # rules | llm | unknown


@dataclass
class RulesResult:
    result: ClassifyResult
    top_score: float
    margin: float


def _score_skills(text: str) -> Dict[str, float]:
    scores: Dict[str, float] = {}
    for skill, weight, pattern in _SIGNALS:
        if pattern.search(text):
            scores[skill] = scores.get(skill, 0.0) + weight
    return scores


def classify_with_rules(text: str) -> RulesResult:
    """Score every skill and return the argmax with its score and margin."""
    scores = _score_skills(text)
    if not scores:
        return RulesResult(ClassifyResult(UNKNOWN_SKILL, 0.2, "unknown"), 0.0, 0.0)

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    top_skill, top_score = ranked[0]
    runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = top_score - runner_up

    skill = normalize_skill(top_skill)
    if skill == UNKNOWN_SKILL:
        return RulesResult(ClassifyResult(UNKNOWN_SKILL, 0.2, "unknown"), top_score, margin)

    # Confidence grows with absolute score and with how decisively it leads.
    conf = max(0.5, min(0.95, 0.55 + 0.08 * top_score + 0.05 * margin))
    return RulesResult(ClassifyResult(skill, round(conf, 2), "rules"), top_score, margin)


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

    Text is cleaned first. A clearly-winning rules match is returned without an
    LLM call; otherwise the LLM is consulted and reconciled with the rules
    guess. ``prefer_llm=True`` tries the LLM first, then falls back to rules.
    """
    text = clean_problem_text((text or "").strip())
    if not text:
        return ClassifyResult(skill=UNKNOWN_SKILL, confidence=0.0, method="unknown")

    if prefer_llm:
        llm_result = classify_with_llm(text, llm_fn=llm_fn)
        if llm_result is not None and llm_result.skill != UNKNOWN_SKILL:
            return llm_result

    rules = classify_with_rules(text)
    clear_winner = (
        rules.result.skill != UNKNOWN_SKILL
        and rules.top_score >= _CLEAR_MIN_SCORE
        and rules.margin >= _CLEAR_MIN_MARGIN
    )
    if clear_winner:
        return rules.result

    # Weak / ambiguous / unknown -> ask the LLM and reconcile.
    llm_result = classify_with_llm(text, llm_fn=llm_fn)
    if llm_result is not None:
        if llm_result.skill != UNKNOWN_SKILL:
            if llm_result.skill == rules.result.skill:
                # Agreement -> boost confidence, keep the (rules) provenance.
                conf = min(0.98, max(rules.result.confidence, llm_result.confidence) + 0.1)
                return ClassifyResult(rules.result.skill, round(conf, 2), "rules")
            return llm_result
        # LLM abstains: trust a rules guess if we have one.
        if rules.result.skill != UNKNOWN_SKILL:
            return rules.result
        return llm_result

    # No LLM available: best rules guess (possibly unknown).
    return rules.result
