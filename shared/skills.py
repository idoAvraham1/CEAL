"""Loader / validator for shared/skills.yaml — the single source of truth.

Every service imports from here instead of hardcoding skill keys.

    from shared.skills import (
        SKILLS, is_valid_skill, normalize_skill, UNKNOWN_SKILL,
        primary_skill_keys, get_skill_grade_range,
    )

Design goals:
    - Zero heavy deps (only PyYAML) so every service can import it.
    - Deterministic: the YAML file ships in each image / on PYTHONPATH.
    - Alias resolution so free-text skill guesses from the parser/LLM map onto
      a canonical key before RAG lookup or session generation.
"""

from __future__ import annotations

import functools
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

# ---------------------------------------------------------------------------
# Locating skills.yaml
#
# 1. Explicit override via SKILLS_YAML_PATH (used in Docker where shared/ is
#    copied to a known location).
# 2. Alongside this module (default for local dev / monorepo import).
# ---------------------------------------------------------------------------
_DEFAULT_PATH = Path(__file__).with_name("skills.yaml")


def _resolve_path() -> Path:
    override = os.getenv("SKILLS_YAML_PATH")
    if override:
        return Path(override)
    return _DEFAULT_PATH


UNKNOWN_SKILL = "unknown"


@dataclass(frozen=True)
class Skill:
    key: str
    domain: str
    grade_band: str
    title: str
    aliases: tuple[str, ...]
    grade_min: int
    grade_max: int
    primary_scope: bool


def _slug(text: str) -> str:
    """Normalize arbitrary text to a comparable slug: lower, non-alnum -> _."""
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def _parse_grade_band(band: str) -> Tuple[int, int]:
    """Parse '5-8' / '9' style bands into (min, max). Defaults 5–9."""
    band = (band or "").strip()
    m = re.match(r"^(\d+)\s*-\s*(\d+)$", band)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r"^(\d+)$", band)
    if m:
        g = int(m.group(1))
        return g, g
    return 5, 9


@functools.lru_cache(maxsize=1)
def _load() -> Dict[str, object]:
    path = _resolve_path()
    if not path.exists():
        raise FileNotFoundError(f"skills.yaml not found at {path}")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)

    skills: Dict[str, Skill] = {}
    alias_index: Dict[str, str] = {}
    for entry in raw.get("skills", []):
        key = entry["key"]
        aliases = tuple(entry.get("aliases", []) or [])
        band = entry.get("grade_band", "")
        parsed_min, parsed_max = _parse_grade_band(band)
        grade_min = int(entry.get("grade_min", parsed_min))
        grade_max = int(entry.get("grade_max", parsed_max))
        skills[key] = Skill(
            key=key,
            domain=entry.get("domain", ""),
            grade_band=band or f"{grade_min}-{grade_max}",
            title=entry.get("title", key),
            aliases=aliases,
            grade_min=grade_min,
            grade_max=grade_max,
            primary_scope=bool(entry.get("primary_scope", False)),
        )
        # index the key itself + its slug + every alias slug
        alias_index[_slug(key)] = key
        alias_index[_slug(entry.get("title", ""))] = key
        for alias in aliases:
            alias_index[_slug(alias)] = key

    return {
        "version": raw.get("version"),
        "language": raw.get("language", "en"),
        "unknown_key": raw.get("unknown_key", UNKNOWN_SKILL),
        "skills": skills,
        "alias_index": alias_index,
    }


# Public, read-mostly accessors ------------------------------------------------

def _data() -> Dict[str, object]:
    return _load()


SKILLS: Dict[str, Skill] = _data()["skills"]  # type: ignore[assignment]
SKILL_KEYS: List[str] = sorted(SKILLS.keys())


def all_skills() -> Dict[str, Skill]:
    return dict(_data()["skills"])  # type: ignore[arg-type]


def skill_keys() -> List[str]:
    return sorted(_data()["skills"].keys())  # type: ignore[union-attr]


def primary_skill_keys() -> List[str]:
    """Israeli grades 5–9 core RAG scope (primary_scope: true)."""
    skills: Dict[str, Skill] = _data()["skills"]  # type: ignore[assignment]
    return sorted(k for k, s in skills.items() if s.primary_scope)


def get_skill_grade_range(key: str) -> Tuple[int, int]:
    """Return (grade_min, grade_max) for a canonical skill key."""
    skill = get_skill(key)
    if skill is None:
        return 5, 9
    return skill.grade_min, skill.grade_max


def is_valid_skill(key: Optional[str]) -> bool:
    if not key:
        return False
    return key in _data()["skills"]  # type: ignore[operator]


def normalize_skill(raw_key: Optional[str]) -> str:
    """Map a free-text / alias skill onto a canonical key.

    Returns the canonical key, or ``UNKNOWN_SKILL`` when nothing matches.
    The session's generic_fallback playbook handles the unknown case.
    """
    if not raw_key:
        return UNKNOWN_SKILL
    if raw_key in _data()["skills"]:  # type: ignore[operator]
        return raw_key
    slug = _slug(raw_key)
    alias_index: Dict[str, str] = _data()["alias_index"]  # type: ignore[assignment]
    return alias_index.get(slug, UNKNOWN_SKILL)


def get_skill(key: str) -> Optional[Skill]:
    return _data()["skills"].get(key)  # type: ignore[union-attr]


if __name__ == "__main__":  # pragma: no cover - tiny CLI for sanity checks
    print(f"{len(SKILL_KEYS)} skills loaded (v{_data()['version']}):")
    for k in SKILL_KEYS:
        s = SKILLS[k]
        scope = "PRIMARY" if s.primary_scope else "secondary"
        print(f"  {k:40s} [{s.domain}] grades {s.grade_min}-{s.grade_max} ({scope})")
    print(f"\nPrimary RAG scope ({len(primary_skill_keys())}): {', '.join(primary_skill_keys())}")
