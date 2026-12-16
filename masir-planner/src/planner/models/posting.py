"""
Job posting model for planner aggregation logic.
"""

from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass
class JobPosting:
    """Individual job posting data for market demand aggregation."""

    id: str
    title: str
    company: str
    posted_date: date
    skills: list[str]
    location: str
    remote: bool
    source: Literal["resana", "jaryan_mirror"] = "resana"
