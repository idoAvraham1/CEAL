"""Content generation for the session graph.

`LLMContentGenerator` goes through shared/llm.py (`get_chat_model`) only — no
vendor SDK is imported here. `FakeContentGenerator` returns deterministic,
non-spoiling content so the graph + endpoint can be tested fully offline with no
API key or network.
"""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import List, Optional, Protocol

from .config import settings

log = logging.getLogger("session.generator")


# #region agent log
def _agent_dbg(hypothesis_id: str, location: str, message: str, data: dict | None = None) -> None:
    """Debug-mode NDJSON to host ingest (Docker → host.docker.internal)."""
    payload = {
        "sessionId": "152f39",
        "runId": "pre-fix",
        "hypothesisId": hypothesis_id,
        "location": location,
        "message": message,
        "data": data or {},
        "timestamp": int(time.time() * 1000),
    }
    body = json.dumps(payload).encode("utf-8")
    for host in ("host.docker.internal", "127.0.0.1"):
        try:
            req = urllib.request.Request(
                f"http://{host}:7315/ingest/d9cacaab-1d5e-420f-a713-5085f75a4100",
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "X-Debug-Session-Id": "152f39",
                },
                method="POST",
            )
            urllib.request.urlopen(req, timeout=1.5)
            return
        except Exception:
            continue
# #endregion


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


def _fill_prompt(template: str, **kwargs: object) -> str:
    """Replace ``{name}`` placeholders without interpreting braces inside values.

    Needed when injecting ``anti_spoil_policy.md`` (contains JSON ``{...}``).
    """
    out = template
    for key, value in kwargs.items():
        out = out.replace("{" + key + "}", str(value))
    return out


class ContentGenerator(Protocol):
    def diagnose(self, *, problem_text: str, skill: str, attempt: str,
                 grounding_context: str) -> dict: ...
    def hints(self, *, problem_text: str, skill: str, attempt: str,
              grounding_context: str, misconception: str = "",
              revision_notes: str = "") -> dict: ...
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

    def _invoke(self, user_prompt: str, *, step: str = "unknown") -> dict:
        # #region agent log
        model_name = os.getenv("MODEL_NAME", "?")
        t0 = time.time()
        _agent_dbg(
            "C",
            "generator.py:_invoke:start",
            "llm_invoke_start",
            {"step": step, "model": model_name, "prompt_chars": len(user_prompt)},
        )
        # #endregion
        try:
            resp = self._chat().invoke(
                [("system", self._system), ("user", user_prompt)]
            )
            content = getattr(resp, "content", str(resp))
            if not isinstance(content, str):
                content = str(content or "")
            # #region agent log
            _agent_dbg(
                "A",
                "generator.py:_invoke:done",
                "llm_invoke_done",
                {
                    "step": step,
                    "model": model_name,
                    "elapsed_ms": int((time.time() - t0) * 1000),
                    "content_len": len(content),
                    "content_empty": not bool(content.strip()),
                    "content_preview": content[:80],
                },
            )
            # #endregion
            if not content.strip():
                # One retry — free/flaky providers sometimes return 200 + empty.
                # #region agent log
                _agent_dbg(
                    "A",
                    "generator.py:_invoke:retry",
                    "empty_content_retry",
                    {"step": step, "model": model_name},
                )
                # #endregion
                resp = self._chat().invoke(
                    [("system", self._system), ("user", user_prompt)]
                )
                content = getattr(resp, "content", str(resp))
                if not isinstance(content, str):
                    content = str(content or "")
            return _parse_json(content)
        except Exception as exc:
            # #region agent log
            _agent_dbg(
                "A",
                "generator.py:_invoke:error",
                "llm_invoke_error",
                {
                    "step": step,
                    "model": model_name,
                    "elapsed_ms": int((time.time() - t0) * 1000),
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:200],
                },
            )
            # #endregion
            raise

    def diagnose(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        prompt = _load_prompt("diagnose.txt").format(
            skill=skill, problem_text=problem_text, attempt=attempt or "(none)",
            grounding_context=grounding_context,
        )
        data = self._invoke(prompt, step="diagnose")
        return {
            "detected": bool(data.get("detected", False)),
            "misconception": str(data.get("misconception", "")).strip(),
        }

    def hints(self, *, problem_text, skill, attempt, grounding_context,
              misconception="", revision_notes="") -> dict:
        from shared.anti_spoil import load_anti_spoil_policy

        prompt = _fill_prompt(
            _load_prompt("hints.txt"),
            skill=skill,
            problem_text=problem_text,
            attempt=attempt or "(none)",
            misconception=misconception or "(none)",
            revision_notes=revision_notes or "(none)",
            grounding_context=grounding_context,
            num_hints=settings.num_hints,
            anti_spoil_policy=load_anti_spoil_policy(),
        )
        return self._invoke(prompt, step="hints")

    def twins(self, *, problem_text, skill, grounding_context) -> List[dict]:
        prompt = _load_prompt("twins.txt").format(
            skill=skill, problem_text=problem_text,
            grounding_context=grounding_context, num_twins=settings.num_twins,
        )
        return self._invoke(prompt, step="twins").get("twins", [])

    def parent_answer(self, *, problem_text, skill, grounding_context) -> dict:
        prompt = _load_prompt("parent_answer.txt").format(
            skill=skill, problem_text=problem_text, grounding_context=grounding_context,
        )
        data = self._invoke(prompt, step="parent_answer")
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
        data = self._invoke(prompt, step="verify")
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
                 twin_answer_value: str = "7", leak: bool = False,
                 verify_fix_answer: Optional[str] = None):
        self.parent_answer_value = parent_answer_value
        self.twin_answer_value = twin_answer_value
        self.leak = leak  # when True, deliberately leak to exercise the self-check
        self.last_revision_notes: Optional[str] = None
        # When set, verify() rewrites parent_answer (exercises verify_twins).
        self.verify_fix_answer = verify_fix_answer
        self.verify_calls = 0
        self.verify_problems: List[str] = []
        self.hints_calls = 0
        self.twins_calls = 0
        self.parent_answer_calls = 0

    def diagnose(self, *, problem_text, skill, attempt, grounding_context) -> dict:
        if not attempt:
            return {"detected": False, "misconception": ""}
        return {
            "detected": True,
            "misconception": f"The attempt suggests a common {skill} slip; "
                             "revisit the first step of the method.",
        }

    def hints(self, *, problem_text, skill, attempt, grounding_context,
              misconception="", revision_notes="") -> dict:
        self.hints_calls += 1
        self.last_revision_notes = revision_notes or None
        notes = (revision_notes or "").strip()
        if notes and notes != "(none)":
            first = (
                "Let's aim at what still doesn't click — "
                "rebuild the method from the gap you named, without the final answer."
            )
            targets = True
        elif misconception:
            first = (
                f"You tried something — let's look at the first step for {skill} again."
            )
            targets = True
        else:
            first = (
                f"Restate the problem in your own words and note it uses {skill}."
            )
            targets = False
        base = [
            first,
            "Recall the rule or formula that applies, then plan the first step.",
            "Set up that first step and carry it out; check your result is reasonable.",
        ]
        if self.leak:
            base[2] = f"The final answer is {self.parent_answer_value}."
        return {
            "hints": [
                {"level": i + 1, "text": t, "targets_mistake": (i == 0 and targets)}
                for i, t in enumerate(base)
            ],
            "teaching_notes": "Coach through the steps; keep the answer parent-only.",
            "misconceptions_used": ["rushing to compute before planning"],
        }

    def twins(self, *, problem_text, skill, grounding_context) -> List[dict]:
        self.twins_calls += 1
        return [
            {
                "problem_text": f"Warm-up practice for {skill}.",
                "parent_answer": self.twin_answer_value,
                "difficulty": "warm_up",
                "solution_steps": [
                    "Set up the same method with smaller numbers.",
                    f"Carry it out to get {self.twin_answer_value}.",
                ],
            },
            {
                "problem_text": f"Stretch practice for {skill}.",
                "parent_answer": self.twin_answer_value,
                "difficulty": "stretch",
                "solution_steps": [
                    "Identify the same skill in a harder wrapper.",
                    f"Apply the method; the answer is {self.twin_answer_value}.",
                ],
            },
        ]

    def parent_answer(self, *, problem_text, skill, grounding_context) -> dict:
        self.parent_answer_calls += 1
        return {"parent_answer": self.parent_answer_value,
                "solution_steps": ["Step 1: set up the method.",
                                   "Step 2: carry it out.",
                                   f"Step 3: the result is {self.parent_answer_value}."],
                "concept_summary": f"This problem practises {skill}, a core "
                                   "grades 5-9 skill."}

    def verify(self, *, problem_text, skill, parent_answer, solution_steps) -> dict:
        self.verify_calls += 1
        self.verify_problems.append(problem_text)
        if self.verify_fix_answer is not None:
            steps = list(solution_steps) if solution_steps else []
            # Keep steps consistent with the rewritten answer (reconcile reads last step).
            closing = f"Verified result is {self.verify_fix_answer}."
            if steps:
                steps = list(steps)
                steps[-1] = closing
            else:
                steps = [closing]
            return {
                "parent_answer": self.verify_fix_answer,
                "solution_steps": steps,
            }
        return {"parent_answer": parent_answer, "solution_steps": solution_steps}
