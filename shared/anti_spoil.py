"""Load the shared anti-spoil policy (session + guardrails).

Canonical text: ``shared/anti_spoil_policy.md``. Prefer path next to
``SKILLS_YAML_PATH`` so Docker mounts stay a single source of truth.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

_POLICY_NAME = "anti_spoil_policy.md"


def _candidate_paths() -> list[Path]:
    paths: list[Path] = []
    skills = os.getenv("SKILLS_YAML_PATH", "").strip()
    if skills:
        paths.append(Path(skills).expanduser().resolve().parent / _POLICY_NAME)
    # Package-adjacent (repo shared/ when imported as shared.anti_spoil)
    paths.append(Path(__file__).resolve().parent / _POLICY_NAME)
    return paths


@lru_cache(maxsize=1)
def load_anti_spoil_policy() -> str:
    """Return the full policy markdown, or a short hard-coded fallback."""
    for path in _candidate_paths():
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return (
        "ANTI-SPOIL (fallback): Hints may set up the final step using problem "
        "numbers and formulas in words. Never state the final answer or finish "
        "the arithmetic that yields it (e.g. do not write '= 40'). "
        "Fail codes: SPOIL_DETECTED (answer value leak), FULL_SOLUTION "
        "(states answer or completed calculation)."
    )
