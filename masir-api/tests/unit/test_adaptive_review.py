"""
Unit tests for adaptive replanning trigger logic.

Per spec and Constitution Principle I:
- Trigger when 2 consecutive weeks have < 50% completion rate
- Trigger when 3 'hard' reflections are recorded
- Tone must be blameless, encouraging, and free of pressure/guilt
"""

from masir_api.services.weekly_service import should_trigger_adaptive_replanning


def test_no_trigger_on_normal_progress():
    """Verify normal completion rates and easy/normal reflections do not trigger replanning."""
    completion_rates = [0.8, 0.9, 0.75]
    hard_reflections = 0

    should_replan, reason = should_trigger_adaptive_replanning(
        recent_completion_rates=completion_rates,
        hard_reflection_count=hard_reflections,
    )
    assert should_replan is False
    assert reason is None


def test_no_trigger_on_single_low_week():
    """Verify a single week under 50% does not trigger replanning (resilient to temporary drops)."""
    completion_rates = [0.35, 0.85, 0.90]
    hard_reflections = 1

    should_replan, reason = should_trigger_adaptive_replanning(
        recent_completion_rates=completion_rates,
        hard_reflection_count=hard_reflections,
    )
    assert should_replan is False
    assert reason is None


def test_trigger_on_two_consecutive_low_weeks():
    """Verify 2 consecutive weeks < 50% triggers blameless replanning suggestion."""
    completion_rates = [0.4, 0.3, 0.85]
    hard_reflections = 0

    should_replan, reason = should_trigger_adaptive_replanning(
        recent_completion_rates=completion_rates,
        hard_reflection_count=hard_reflections,
    )
    assert should_replan is True
    assert reason is not None
    # Verify supportive, blameless Persian tone
    assert "دو هفتهٔ پشت سر هم کمتر از نصف" in reason
    assert "با وقتی که دارید هماهنگ کنید" in reason
    # Verify no blame or guilt words
    assert "تنبل" not in reason
    assert "شکست" not in reason
    assert "عقب‌افتادگی" not in reason


def test_trigger_on_three_hard_reflections():
    """Verify 3 'hard' reflections trigger workload reduction recommendation."""
    completion_rates = [0.6, 0.7]
    hard_reflections = 3

    should_replan, reason = should_trigger_adaptive_replanning(
        recent_completion_rates=completion_rates,
        hard_reflection_count=hard_reflections,
    )
    assert should_replan is True
    assert reason is not None
    assert "سه بار گفتید هفته سخت بود" in reason
    assert "کارهای هر هفته را کمتر کنید" in reason


def test_no_trigger_on_two_hard_reflections():
    """Verify fewer than 3 hard reflections do not trigger replanning."""
    completion_rates = [0.7, 0.8]
    hard_reflections = 2

    should_replan, reason = should_trigger_adaptive_replanning(
        recent_completion_rates=completion_rates,
        hard_reflection_count=hard_reflections,
    )
    assert should_replan is False
    assert reason is None
