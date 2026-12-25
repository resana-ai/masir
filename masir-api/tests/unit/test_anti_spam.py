"""
Unit tests for anti-spam backoff and the monthly check-in transition (T090).

Per spec ("Anti-spam" row, `masir-nudges`):
- After 3 unresponded weeks, only a monthly "Do you want to continue?" message
- Any response or login restores the normal routine
- Reminders can be paused with one click

Progressive (exponential-style) taper before the monthly cutoff, so cadence
halves as silence grows instead of hammering a disengaged user:
- 0 unresponded weeks: weekly plan + midweek + week summary
- 1 unresponded week:  weekly plan + week summary (midweek dropped)
- 2 unresponded weeks: weekly plan only
- 3+ unresponded weeks: monthly check-in only, at most once every 30 days
"""

from datetime import UTC, datetime, timedelta

import pytest

from masir_api.models.notification import NudgeKind
from masir_api.services.anti_spam_service import (
    MONTHLY_CHECKIN_INTERVAL,
    UNRESPONDED_WEEKS_THRESHOLD,
    AntiSpamState,
    BackoffMode,
    allowed_kinds,
    backoff_mode,
    close_week,
    decide_dispatch,
    pause,
    record_sent,
    register_response,
    resume,
)

NOW = datetime(2026, 10, 10, 4, 30, tzinfo=UTC)  # Saturday 08:00 Tehran

WEEKLY_KINDS = {NudgeKind.WEEKLY_PLAN, NudgeKind.MIDWEEK, NudgeKind.WEEK_SUMMARY}


def _state_after_silent_weeks(weeks: int) -> AntiSpamState:
    state = AntiSpamState()
    for _ in range(weeks):
        state = close_week(state, responded=False, nudges_sent=True)
    return state


# ---------------------------------------------------------------------------
# Thresholds and tapering
# ---------------------------------------------------------------------------


def test_threshold_is_three_unresponded_weeks():
    assert UNRESPONDED_WEEKS_THRESHOLD == 3
    assert timedelta(days=30) == MONTHLY_CHECKIN_INTERVAL


def test_fresh_user_receives_all_weekly_nudges():
    assert allowed_kinds(0) == frozenset(WEEKLY_KINDS)


def test_one_silent_week_drops_midweek_nudge():
    assert allowed_kinds(1) == frozenset({NudgeKind.WEEKLY_PLAN, NudgeKind.WEEK_SUMMARY})


def test_two_silent_weeks_keep_only_weekly_plan():
    assert allowed_kinds(2) == frozenset({NudgeKind.WEEKLY_PLAN})


@pytest.mark.parametrize("weeks", [3, 4, 10, 52])
def test_three_or_more_silent_weeks_allow_only_monthly_checkin(weeks):
    assert allowed_kinds(weeks) == frozenset({NudgeKind.MONTHLY_CHECKIN})
    assert backoff_mode(weeks) is BackoffMode.MONTHLY


@pytest.mark.parametrize("weeks", [0, 1, 2])
def test_below_threshold_mode_is_normal(weeks):
    assert backoff_mode(weeks) is BackoffMode.NORMAL


def test_allowed_kinds_never_grow_as_silence_grows():
    """Cadence must be monotonically non-increasing with silence (no surprise bursts)."""
    sizes = [len(allowed_kinds(n)) for n in range(6)]
    assert sizes == sorted(sizes, reverse=True)


def test_negative_counter_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        allowed_kinds(-1)


# ---------------------------------------------------------------------------
# Week closing / counters
# ---------------------------------------------------------------------------


def test_unresponded_week_increments_counter():
    state = close_week(AntiSpamState(), responded=False, nudges_sent=True)
    assert state.consecutive_unresponded == 1


def test_responded_week_resets_counter():
    state = _state_after_silent_weeks(2)
    state = close_week(state, responded=True, nudges_sent=True)
    assert state.consecutive_unresponded == 0


def test_week_without_any_sends_does_not_count_as_unresponded():
    """A paused or fully-disabled week must not push the user toward monthly mode."""
    state = close_week(AntiSpamState(), responded=False, nudges_sent=False)
    assert state.consecutive_unresponded == 0


# ---------------------------------------------------------------------------
# Dispatch decisions
# ---------------------------------------------------------------------------


def test_normal_user_gets_weekly_plan():
    decision = decide_dispatch(AntiSpamState(), NudgeKind.WEEKLY_PLAN, NOW)
    assert decision.allowed is True


def test_tapered_kind_is_blocked_with_reason():
    state = _state_after_silent_weeks(1)
    decision = decide_dispatch(state, NudgeKind.MIDWEEK, NOW)
    assert decision.allowed is False
    assert decision.reason == "tapered"


def test_monthly_mode_blocks_weekly_plan():
    state = _state_after_silent_weeks(3)
    decision = decide_dispatch(state, NudgeKind.WEEKLY_PLAN, NOW)
    assert decision.allowed is False
    assert decision.reason == "monthly_backoff"


def test_first_monthly_checkin_is_sent_immediately_on_transition():
    state = _state_after_silent_weeks(3)
    decision = decide_dispatch(state, NudgeKind.MONTHLY_CHECKIN, NOW)
    assert decision.allowed is True


def test_monthly_checkin_is_limited_to_once_per_30_days():
    state = record_sent(_state_after_silent_weeks(3), NudgeKind.MONTHLY_CHECKIN, NOW)

    too_soon = decide_dispatch(state, NudgeKind.MONTHLY_CHECKIN, NOW + timedelta(days=29))
    assert too_soon.allowed is False
    assert too_soon.reason == "monthly_interval"
    assert too_soon.next_allowed == NOW + MONTHLY_CHECKIN_INTERVAL

    on_time = decide_dispatch(state, NudgeKind.MONTHLY_CHECKIN, NOW + timedelta(days=30))
    assert on_time.allowed is True


def test_monthly_checkin_is_never_sent_to_engaged_users():
    decision = decide_dispatch(AntiSpamState(), NudgeKind.MONTHLY_CHECKIN, NOW)
    assert decision.allowed is False
    assert decision.reason == "not_in_backoff"


# ---------------------------------------------------------------------------
# Recovery: any response or login restores the normal routine
# ---------------------------------------------------------------------------


def test_response_in_monthly_mode_restores_normal_routine():
    state = _state_after_silent_weeks(5)
    state = register_response(state, NOW)
    assert state.consecutive_unresponded == 0
    assert state.last_response_at == NOW
    assert backoff_mode(state.consecutive_unresponded) is BackoffMode.NORMAL
    assert decide_dispatch(state, NudgeKind.MIDWEEK, NOW).allowed is True


# ---------------------------------------------------------------------------
# One-click pause
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("kind", list(NudgeKind))
def test_paused_user_receives_nothing(kind):
    state = pause(AntiSpamState())
    decision = decide_dispatch(state, kind, NOW)
    assert decision.allowed is False
    assert decision.reason == "paused"


def test_paused_user_receives_no_monthly_checkin_either():
    state = pause(_state_after_silent_weeks(4))
    assert decide_dispatch(state, NudgeKind.MONTHLY_CHECKIN, NOW).allowed is False


def test_resume_gives_a_fresh_start():
    state = resume(pause(_state_after_silent_weeks(4)))
    assert state.is_paused is False
    assert state.consecutive_unresponded == 0
    assert decide_dispatch(state, NudgeKind.WEEKLY_PLAN, NOW).allowed is True


def test_state_transitions_are_immutable():
    original = AntiSpamState()
    close_week(original, responded=False, nudges_sent=True)
    pause(original)
    assert original == AntiSpamState()
