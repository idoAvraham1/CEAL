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


class ContentGenerator(Protocol):
    def hints(self, *, problem_text: str, skill: str, attempt: str,
              grounding_context: str) -> dict: ...
    def twins(self, *, problem_text: str, skill: str,
              grounding_context: str) -> List[dict]: ...
    def parent_answer(self, *, problem_text: str, skill: str,
                      grounding_context: str) -> dict: ...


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

    def hints(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        prompt = _load_prompt("hints.txt").format(
            skill=skill, problem_text=problem_text, attempt=attempt or "(none)",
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
        return self._invoke(prompt)


class FakeContentGenerator:
    """Deterministic, non-spoiling generator for offline tests.

    Produces generic hints that never contain the parent answer, plus twins and
    a fixed parent answer. Lets us assert graph behaviour (fallback path,
    anti-spoil, packaging) without an LLM.
    """

    def __init__(self, parent_answer_value: str = "42",
                 twin_answer_value: str = "7", leak: bool = False):
        self.parent_answer_value = parent_answer_value
        self.twin_answer_value = twin_answer_value
        self.leak = leak  # when True, deliberately leak to exercise the self-check

    def hints(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        base = [
            f"Restate the problem in your own words and note it uses {skill}.",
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
            {"problem_text": f"Practice A for {skill}.",
             "parent_answer": self.twin_answer_value},
            {"problem_text": f"Practice B for {skill}.",
             "parent_answer": self.twin_answer_value},
        ]

    def parent_answer(self, *, problem_text, skill, grounding_context) -> dict:
        return {"parent_answer": self.parent_answer_value,
                "worked_solution": "Step 1 ... Step 2 ..."}
