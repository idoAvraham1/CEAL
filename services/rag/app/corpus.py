"""Corpus loader: reads YAML docs and validates skill tags against skills.yaml."""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass
from typing import List

import yaml

from shared.skills import get_skill_grade_range, is_valid_skill

VALID_DOC_TYPES = {"playbook", "misconception", "twin_template"}


@dataclass(frozen=True)
class Doc:
    id: str
    skill: str
    doc_type: str
    title: str
    text: str
    grade_min: int
    grade_max: int

    def embed_text(self) -> str:
        # Index title + text + skill so lexical/embedding retrieval can match a
        # student's problem phrasing and the skill name.
        return f"{self.title}. skill: {self.skill}. {self.text}"


def _resolve_grades(entry: dict, skill: str) -> tuple[int, int]:
    """Use explicit doc grades, else fall back to the skill's grade range."""
    sk_min, sk_max = get_skill_grade_range(skill)
    g_min = entry.get("grade_min", sk_min)
    g_max = entry.get("grade_max", sk_max)
    return int(g_min), int(g_max)


def load_corpus(corpus_dir: str) -> List[Doc]:
    """Load and validate every corpus doc. Raises on invalid skill/doc_type or
    duplicate ids so a broken corpus fails fast at startup / seed time."""
    docs: List[Doc] = []
    seen: set[str] = set()
    files = sorted(glob.glob(os.path.join(corpus_dir, "*.yaml")))
    if not files:
        raise FileNotFoundError(f"No corpus YAML files found in {corpus_dir}")

    for path in files:
        with open(path, "r", encoding="utf-8") as fh:
            entries = yaml.safe_load(fh) or []
        for e in entries:
            doc_id = e["id"]
            if doc_id in seen:
                raise ValueError(f"Duplicate corpus doc id: {doc_id} in {path}")
            seen.add(doc_id)

            skill = e["skill"]
            if not is_valid_skill(skill):
                raise ValueError(
                    f"Doc {doc_id} tagged with unknown skill {skill!r} "
                    f"(not in shared/skills.yaml)"
                )
            doc_type = e["doc_type"]
            if doc_type not in VALID_DOC_TYPES:
                raise ValueError(f"Doc {doc_id} has invalid doc_type {doc_type!r}")

            grade_min, grade_max = _resolve_grades(e, skill)
            docs.append(
                Doc(
                    id=doc_id,
                    skill=skill,
                    doc_type=doc_type,
                    title=e.get("title", doc_id),
                    text=" ".join(e["text"].split()),
                    grade_min=grade_min,
                    grade_max=grade_max,
                )
            )
    return docs
