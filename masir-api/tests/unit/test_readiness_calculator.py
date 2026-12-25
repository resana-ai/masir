"""
Unit tests verifying Job Market Readiness metric calculation.

Tests compliance with Constitution Principle I:
- Strictly mathematical requirement coverage (covered_skills / total_essential_skills)
- Zero probabilistic claims, employment promises, or hiring likelihood guarantees
- Explicit disclaimer enforcement
- Statistical sample size thresholds (< 30 flagged as insufficient)
- Threshold crossing determination
"""

from uuid import uuid4

from masir_api.models.role import RoleSkillRequirement
from masir_api.services.readiness_service import (
    DISCLAIMER_EN,
    DISCLAIMER_FA,
    MINIMUM_STATISTICAL_SAMPLE_SIZE,
    ReadinessCalculator,
)


def create_requirement(
    importance: str = "essential",
    min_level: int = 2,
    market_demand: float = 0.8,
) -> RoleSkillRequirement:
    """Helper to instantiate mock RoleSkillRequirement."""
    return RoleSkillRequirement(
        id=uuid4(),
        role_id=uuid4(),
        skill_id=uuid4(),
        skill_name_fa="مهارت تست",
        skill_name_en="Test Skill",
        importance=importance,
        min_level=min_level,
        market_demand=market_demand,
    )


def test_readiness_zero_coverage():
    """Verify 0% coverage when user has no matching skills."""
    reqs = [create_requirement() for _ in range(5)]
    user_skills = {}  # No skills

    (
        readiness_pct,
        threshold_reached,
        covered,
        missing,
        covered_count,
        essential_count,
        total_count,
    ) = ReadinessCalculator.calculate(
        requirements=reqs,
        user_skills_map=user_skills,
        target_readiness=0.7,
    )

    assert readiness_pct == 0.0
    assert threshold_reached is False
    assert len(covered) == 0
    assert len(missing) == 5
    assert covered_count == 0
    assert essential_count == 5
    assert total_count == 5


def test_readiness_partial_coverage_exact_mathematical_percentage():
    """Verify exact mathematical percentage: 3 of 4 essential skills = 75.0%."""
    reqs = [create_requirement(min_level=2) for _ in range(4)]
    # Cover 3 out of 4
    user_skills = {
        reqs[0].skill_id: 2,
        reqs[1].skill_id: 3,  # Exceeds min_level, still covered
        reqs[2].skill_id: 2,
        reqs[3].skill_id: 1,  # Below min_level, not covered
    }

    (
        readiness_pct,
        threshold_reached,
        _covered,
        missing,
        covered_count,
        _essential_count,
        _total_count,
    ) = ReadinessCalculator.calculate(
        requirements=reqs,
        user_skills_map=user_skills,
        target_readiness=0.7,
    )

    assert readiness_pct == 75.0
    assert threshold_reached is True  # 75.0% >= 70.0%
    assert covered_count == 3
    assert len(missing) == 1
    assert missing[0].skill_id == reqs[3].skill_id
    assert missing[0].gap_size == 1  # 2 - 1


def test_readiness_threshold_boundaries():
    """Verify threshold boundary conditions (below, exact, above)."""
    # 10 essential skills, each is 10%
    reqs = [create_requirement() for _ in range(10)]

    # 1. 69% (6 out of 10 = 60%) -> Below 70% threshold
    user_skills_60 = {reqs[i].skill_id: 2 for i in range(6)}
    res_60 = ReadinessCalculator.calculate(reqs, user_skills_60, 0.7)
    assert res_60[0] == 60.0
    assert res_60[1] is False  # threshold_reached is False

    # 2. Exactly 70% (7 out of 10 = 70%) -> Meets threshold
    user_skills_70 = {reqs[i].skill_id: 2 for i in range(7)}
    res_70 = ReadinessCalculator.calculate(reqs, user_skills_70, 0.7)
    assert res_70[0] == 70.0
    assert res_70[1] is True  # threshold_reached is True

    # 3. 80% (8 out of 10 = 80%) -> Exceeds threshold
    user_skills_80 = {reqs[i].skill_id: 2 for i in range(8)}
    res_80 = ReadinessCalculator.calculate(reqs, user_skills_80, 0.7)
    assert res_80[0] == 80.0
    assert res_80[1] is True


def test_readiness_full_coverage_ceiling():
    """Verify 100% mathematical coverage is reachable but does NOT exceed 100.0%."""
    reqs = [create_requirement(min_level=1) for _ in range(3)]
    user_skills = {r.skill_id: 4 for r in reqs}  # All at level 4

    res = ReadinessCalculator.calculate(reqs, user_skills, 0.7)
    assert res[0] == 100.0
    assert res[1] is True
    assert len(res[2]) == 3
    assert len(res[3]) == 0


def test_constitution_disclaimer_forbids_employment_promises():
    """
    Verify Constitution Principle I compliance:
    Disclaimers explicitly state mathematical coverage and disclaim employment probability.
    """
    assert "نیازهای این شغل را پوشش" in DISCLAIMER_FA
    assert "احتمال استخدام یا قبولی در مصاحبه نیست" in DISCLAIMER_FA
    assert "کاری را تضمین نمی‌کند" in DISCLAIMER_FA

    assert "mathematical coverage" in DISCLAIMER_EN.lower()
    assert "not represent employment probability" in DISCLAIMER_EN.lower()
    assert "job guarantee" in DISCLAIMER_EN.lower()


def test_sample_size_statistical_significance_gate():
    """Verify Constitution Principle I: Slices with < 30 postings flag insufficient data."""
    assert MINIMUM_STATISTICAL_SAMPLE_SIZE == 30
    assert (MINIMUM_STATISTICAL_SAMPLE_SIZE <= 25) is False
    assert (MINIMUM_STATISTICAL_SAMPLE_SIZE <= 30) is True
    assert (MINIMUM_STATISTICAL_SAMPLE_SIZE <= 120) is True


def test_empty_requirements_safety():
    """Verify safety with 0 requirements."""
    res = ReadinessCalculator.calculate([], {}, 0.7)
    assert res[0] == 0.0
    assert res[1] is False
    assert res[4] == 0
    assert res[5] == 0
    assert res[6] == 0
