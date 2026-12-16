"""
Data models for role suggestion engine.
"""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID


@dataclass
class SkillRequirement:
    """Skill requirement for a role."""

    skill_name: str
    importance: Literal["essential", "bonus"]
    min_level: int = 1  # 1-4 scale


@dataclass
class RoleData:
    """Role data structure for suggestion engine."""

    id: UUID
    slug: str
    title_fa: str
    title_en: str
    level: str
    category: str
    skill_requirements: list[SkillRequirement]
