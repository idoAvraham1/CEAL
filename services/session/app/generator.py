"""Content generation for the session graph.

`LLMContentGenerator` goes through shared/llm.py (`get_chat_model`) only — no
vendor SDK is imported here. `FakeContentGenerator` returns deterministic,
non-spoiling content so the graph + endpoint can be tested fully offline with no
API key or network.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import List, Protocol

from .config import settings

log = logging.getLogger("session.generator")


def _load_prompt(name: str) -> str:
    return (Path(settings.prompts_dir) / name).read_text(encoding="utf-8")


def _parse_json(content: str) -> dict:
    content = content.strip().strip("`")
    if content.lower().startswith("json"):
        content = content[4:]
    start, end = content.find("{"), content.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"model did not return JSON: {content[:200]!r}")
    return json.loads(content[start : end + 1])


def _as_steps(value) -> List[str]:
    """Normalize a worked solution into a list of step strings."""
    if isinstance(value, list):
        return [str(s).strip() for s in value if str(s).strip()]
    text = str(value or "").strip()
    if not text:
        return []
    # Split a paragraph on newlines or sentence boundaries as a fallback.
    parts = [p.strip() for p in text.replace("\r", "\n").split("\n") if p.strip()]
    return parts or [text]


class ContentGenerator(Protocol):
    def diagnose(self, *, problem_text: str, skill: str, attempt: str,
                 grounding_context: str) -> dict: ...
    def hints(self, *, problem_text: str, skill: str, attempt: str,
              grounding_context: str, misconception: str) -> dict: ...
    def twins(self, *, problem_text: str, skill: str,
              grounding_context: str) -> List[dict]: ...
    def parent_answer(self, *, problem_text: str, skill: str,
                      grounding_context: str) -> dict: ...
    def verify(self, *, problem_text: str, skill: str, parent_answer: str,
               solution_steps: List[str]) -> dict: ...


class LLMContentGenerator:
    """Real generator; model injectable for testing."""

    def __init__(self, model=None):
        self._model = model
        self._system = _load_prompt("system.txt")

    def _chat(self):
        if self._model is None:
            from shared.llm import get_chat_model  # lazy
            self._model = get_chat_model(temperature=0.3)
        return self._model

    def _invoke(self, user_prompt: str) -> dict:
        resp = self._chat().invoke(
            [("system", self._system), ("user", user_prompt)]
        )
        content = getattr(resp, "content", str(resp))
        return _parse_json(content)

    def diagnose(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        prompt = _load_prompt("diagnose.txt").format(
            skill=skill, problem_text=problem_text, attempt=attempt or "(none)",
            grounding_context=grounding_context,
        )
        data = self._invoke(prompt)
        return {
            "detected": bool(data.get("detected", False)),
            "misconception": str(data.get("misconception", "")).strip(),
        }

    def hints(self, *, problem_text, skill, attempt, grounding_context,
              misconception="") -> dict:
        prompt = _load_prompt("hints.txt").format(
            skill=skill, problem_text=problem_text, attempt=attempt or "(none)",
            misconception=misconception or "(none)",
            grounding_context=grounding_context, num_hints=settings.num_hints,
        )
        return self._invoke(prompt)

    def twins(self, *, problem_text, skill, grounding_context) -> List[dict]:
        prompt = _load_prompt("twins.txt").format(
            skill=skill, problem_text=problem_text,
            grounding_context=grounding_context, num_twins=settings.num_twins,
        )
        return self._invoke(prompt).get("twins", [])

    def parent_answer(self, *, problem_text, skill, grounding_context) -> dict:
        prompt = _load_prompt("parent_answer.txt").format(
            skill=skill, problem_text=problem_text, grounding_context=grounding_context,
        )
        data = self._invoke(prompt)
        return {
            "parent_answer": str(data.get("parent_answer", "")).strip(),
            "solution_steps": _as_steps(
                data.get("solution_steps") or data.get("worked_solution")
            ),
            "concept_summary": str(data.get("concept_summary", "")).strip(),
        }

    def verify(self, *, problem_text, skill, parent_answer, solution_steps) -> dict:
        prompt = _load_prompt("verify.txt").format(
            skill=skill, problem_text=problem_text,
            parent_answer=parent_answer,
            solution_steps="\n".join(f"- {s}" for s in solution_steps) or "(none)",
        )
        data = self._invoke(prompt)
        return {
            "parent_answer": str(data.get("parent_answer", parent_answer)).strip()
            or parent_answer,
            "solution_steps": _as_steps(data.get("solution_steps")) or solution_steps,
        }


class FakeContentGenerator:
    """Deterministic, non-spoiling generator for offline tests.

    Produces generic hints that never contain the parent answer, plus twins and
    a fixed parent answer. Lets us assert graph behaviour (fallback path,
    diagnosis, anti-spoil, packaging) without an LLM.
    """

    def __init__(self, parent_answer_value: str = "42",
                 twin_answer_value: str = "7", leak: bool = False):
        self.parent_answer_value = parent_answer_value
        self.twin_answer_value = twin_answer_value
        self.leak = leak  # when True, deliberately leak to exercise the self-check

    def diagnose(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        if not attempt:
            return {"detected": False, "misconception": ""}
        return {
            "detected": True,
            "misconception": f"The attempt suggests a common {skill} slip; "
                             "revisit the first step of the method.",
        }

    def hints(self, *, problem_text, skill, attempt, grounding_context,
              misconception="") -> dict:
        first = (
            f"You tried something — let's look at the first step for {skill} again."
            if misconception else
            f"Restate the problem in your own words and note it uses {skill}."
        )
        base = [
            first,
            "Recall the rule or formula that applies, then plan the first step.",
            "Set up that first step and carry it out; check your result is reasonable.",
        ]
        if self.leak:
            base[2] = f"The final answer is {self.parent_answer_value}."
        return {
            "hints": [{"level": i + 1, "text": t} for i, t in enumerate(base)],
            "teaching_notes": "Coach through the steps; keep the answer parent-only.",
            "misconceptions_used": ["rushing to compute before planning"],
        }

    def twins(self, *, problem_text, skill, grounding_context) -> List[dict]:
        return [
            {"problem_text": f"Warm-up practice for {skill}.",
             "parent_answer": self.twin_answer_value, "difficulty": "warm_up"},
            {"problem_text": f"Stretch practice for {skill}.",
             "parent_answer": self.twin_answer_value, "difficulty": "stretch"},
        ]

    def parent_answer(self, *, problem_text, skill, grounding_context) -> dict:
        return {"parent_answer": self.parent_answer_value,
                "solution_steps": ["Step 1: set up the method.",
                                   "Step 2: carry it out.",
                                   f"Step 3: the result is {self.parent_answer_value}."],
                "concept_summary": f"This problem practises {skill}, a core "
                                   "grades 5-9 skill."}

    def verify(self, *, problem_text, skill, parent_answer, solution_steps) -> dict:
        # Deterministic fake: trust the given answer unchanged.
        return {"parent_answer": parent_answer, "solution_steps": solution_steps}
