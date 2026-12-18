"""
Next Step Recommendation Service.

Generates actionable career progression next steps based on current
skill coverage, market readiness, and target role criteria.

Complies with Constitution Principle I:
- Pre-filters Resana job search by verified acquired skills
- Avoids deceptive optimism or promises of hiring
- Highlights actionable, transparent next milestones
"""

import os
from urllib.parse import quote_plus

from masir_api.schemas.readiness import (
    CoveredSkillItem,
    MissingSkillItem,
    NextStepRecommendation,
)


def _demand_fa(share: float | None) -> str:
    return "" if share is None else f" (در {round(share * 100)}٪ آگهی‌ها)"


def _demand_en(share: float | None) -> str:
    return "" if share is None else f" ({round(share * 100)}% market demand)"


class NextStepService:
    """Generates concrete next steps and pre-filtered job search recommendations."""

    @classmethod
    def generate_next_steps(
        cls,
        role_title_fa: str,
        covered_skills: list[CoveredSkillItem],
        missing_skills: list[MissingSkillItem],
        threshold_reached: bool,
        target_readiness: float,
        next_milestone_title_fa: str | None = None,
        next_milestone_title_en: str | None = None,
    ) -> list[NextStepRecommendation]:
        """
        Generate contextual next step recommendations for the user.

        Args:
            role_title_fa: Persian role title
            covered_skills: List of skills user already meets
            missing_skills: List of skills user still needs
            threshold_reached: Whether readiness >= target_readiness
            target_readiness: Goal target threshold (e.g. 0.7)
            next_milestone_title_fa: Optional active milestone title in Persian
            next_milestone_title_en: Optional active milestone title in English
        """
        recommendations: list[NextStepRecommendation] = []

        # Extract covered skill names for filtering
        covered_skill_names_en = [s.skill_name_en for s in covered_skills]
        # The address of Resana's job search is deployment configuration; without it there is no link
        base = os.environ.get("RESANA_JOBS_URL", "").rstrip("/")
        job_search_url = f"{base}?q={quote_plus(role_title_fa)}" if base else None

        target_percent_str = f"{round(target_readiness * 100)}%"

        if threshold_reached:
            # 1. Primary: Job Search matching acquired skills
            recommendations.append(
                NextStepRecommendation(
                    title_fa="دیدن آگهی‌های مناسب شما در رسانا",
                    title_en="Review Matching Job Openings on Resana",
                    description_fa=(
                        f"به آمادگی‌ای که می‌خواستید ({target_percent_str}) رسیده‌اید. "
                        "حالا آگهی‌هایی را ببینید که به مهارت‌های شما می‌خورد."
                    ),
                    description_en=(
                        f"You have reached your readiness target ({target_percent_str}). "
                        "Review active job opportunities matching your acquired skills."
                    ),
                    action_type="job_search",
                    url=job_search_url,
                    filter_skills=covered_skill_names_en[:5],
                )
            )

            # 2. Portfolio / CV evidence review
            recommendations.append(
                NextStepRecommendation(
                    title_fa="مرتب کردن نمونه‌کارها",
                    title_en="Document Practice Projects & Evidence",
                    description_fa=(
                        "پیش از مصاحبه، پروژه‌هایی را که تمام کرده‌اید "
                        "در پروفایل خود مرتب کنید."
                    ),
                    description_en=(
                        "Organize your practice project repositories and live demos "
                        "in your portfolio to substantiate your acquired skills."
                    ),
                    action_type="cv_review",
                    url=None,
                    filter_skills=[],
                )
            )

            # 3. If bonus or remaining skills exist, suggest leveling up
            if missing_skills:
                top_gap = missing_skills[0]
                recommendations.append(
                    NextStepRecommendation(
                        title_fa=f"خوب است یاد بگیرید: {top_gap.skill_name_fa}",
                        title_en=f"Strengthen Bonus Skill: {top_gap.skill_name_en}",
                        description_fa=(
                            f"مهارت «{top_gap.skill_name_fa}»{_demand_fa(top_gap.market_demand)} "
                            "به مهارت‌های شما اضافه می‌شود."
                        ),
                        description_en=(
                            f"Focusing on '{top_gap.skill_name_en}'{_demand_en(top_gap.market_demand)} "
                            "can further expand your skill breadth."
                        ),
                        action_type="milestone_continue",
                        url=None,
                        filter_skills=[top_gap.skill_name_en],
                    )
                )

        else:
            # Threshold not yet reached: Focus on roadmap and prioritized learning
            if next_milestone_title_fa:
                recommendations.append(
                    NextStepRecommendation(
                        title_fa=f"ادامهٔ گام فعلی: {next_milestone_title_fa}",
                        title_en=f"Continue Active Milestone: {next_milestone_title_en or next_milestone_title_fa}",
                        description_fa=(
                            "گام‌های فعلی نقشهٔ راه را تمام کنید تا به آمادگی هدفتان برسید "
                            f"({target_percent_str})."
                        ),
                        description_en=(
                            "Focus on completing current roadmap milestones to reach "
                            f"your target readiness threshold ({target_percent_str})."
                        ),
                        action_type="milestone_continue",
                        url=None,
                        filter_skills=[],
                    )
                )

            if missing_skills:
                top_essential = next(
                    (s for s in missing_skills if s.importance == "essential"),
                    missing_skills[0]
                )
                recommendations.append(
                    NextStepRecommendation(
                        title_fa=f"اول این را یاد بگیرید: {top_essential.skill_name_fa}",
                        title_en=f"Focus on Essential Requirement: {top_essential.skill_name_en}",
                        description_fa=(
                            f"«{top_essential.skill_name_fa}»{_demand_fa(top_essential.market_demand)} "
                            "از مهارت‌های ضروری این شغل است و هنوز به سطح لازم نرسیده‌اید."
                        ),
                        description_en=(
                            f"'{top_essential.skill_name_en}'{_demand_en(top_essential.market_demand)} "
                            "is an essential skill for this role that is still below the required level."
                        ),
                        action_type="milestone_continue",
                        url=None,
                        filter_skills=[top_essential.skill_name_en],
                    )
                )

            # Early exploratory job search to understand requirements
            recommendations.append(
                NextStepRecommendation(
                    title_fa="آشنایی با آگهی‌های این شغل در رسانا",
                    title_en="Explore Market Expectations on Resana",
                    description_fa=(
                        "آگهی‌های کارآموزی و جونیور را ببینید تا بدانید "
                        "کارفرماها برای این شغل چه می‌خواهند."
                    ),
                    description_en=(
                        "Reviewing entry-level and junior job postings helps calibrate "
                        "real employer expectations for this role."
                    ),
                    action_type="job_search",
                    url=job_search_url,
                    filter_skills=covered_skill_names_en[:3],
                )
            )

        return recommendations
