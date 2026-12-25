"""
Unit tests for quiet hours enforcement and timezone conversion (T089).

Per spec (Settings table, `masir-nudges`):
- Default quiet hours are 22:30 to 07:30 in the user's local timezone
- Default timezone is `Asia/Tehran` (UTC+03:30, no DST since 2022)
- A nudge that falls inside quiet hours is deferred to the end of the window,
  never dropped and never sent early
- Weekly scheduling is anchored to the Jalali week (Saturday = day 0)
"""

from datetime import UTC, datetime, time, timedelta

import pytest

from masir_api.workers.nudge_worker import (
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    compute_next_occurrence,
    defer_past_quiet_hours,
    is_within_quiet_hours,
    resolve_timezone,
    to_user_local,
)

TEHRAN_OFFSET = timedelta(hours=3, minutes=30)


# ---------------------------------------------------------------------------
# Quiet-hours window (local wall-clock time)
# ---------------------------------------------------------------------------


def test_default_quiet_hours_are_2230_to_0730():
    assert time(22, 30) == DEFAULT_QUIET_START
    assert time(7, 30) == DEFAULT_QUIET_END


@pytest.mark.parametrize(
    "local_time",
    [time(22, 30), time(23, 0), time(0, 0), time(3, 15), time(7, 29)],
)
def test_times_inside_overnight_window_are_quiet(local_time):
    assert is_within_quiet_hours(local_time) is True


@pytest.mark.parametrize(
    "local_time",
    [time(7, 30), time(8, 0), time(12, 0), time(19, 0), time(20, 0), time(22, 29)],
)
def test_times_outside_overnight_window_are_not_quiet(local_time):
    assert is_within_quiet_hours(local_time) is False


def test_default_reminder_times_are_never_quiet():
    """Saturday 8:00, Tuesday 19:00 and Friday 20:00 defaults must be deliverable."""
    for default_time in (time(8, 0), time(19, 0), time(20, 0)):
        assert is_within_quiet_hours(default_time) is False


def test_same_day_window_without_midnight_wrap():
    start, end = time(13, 0), time(15, 0)
    assert is_within_quiet_hours(time(14, 0), start, end) is True
    assert is_within_quiet_hours(time(12, 59), start, end) is False
    assert is_within_quiet_hours(time(15, 0), start, end) is False


def test_equal_start_and_end_disables_quiet_hours():
    assert is_within_quiet_hours(time(3, 0), time(0, 0), time(0, 0)) is False


# ---------------------------------------------------------------------------
# Timezone conversion
# ---------------------------------------------------------------------------


def test_tehran_offset_is_plus_0330():
    tz = resolve_timezone("Asia/Tehran")
    sample = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)
    assert sample.astimezone(tz).utcoffset() == TEHRAN_OFFSET


def test_unknown_timezone_falls_back_to_tehran():
    tz = resolve_timezone("Mars/Olympus_Mons")
    sample = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)
    assert sample.astimezone(tz).utcoffset() == TEHRAN_OFFSET


def test_to_user_local_converts_utc_to_tehran_wall_clock():
    # 04:30 UTC == 08:00 Tehran
    utc_moment = datetime(2026, 10, 10, 4, 30, tzinfo=UTC)
    local = to_user_local(utc_moment, "Asia/Tehran")
    assert (local.hour, local.minute) == (8, 0)


def test_to_user_local_rejects_naive_datetimes():
    with pytest.raises(ValueError, match="timezone-aware"):
        to_user_local(datetime(2026, 10, 10, 4, 30), "Asia/Tehran")


def test_utc_late_evening_is_quiet_in_tehran():
    """19:30 UTC is 23:00 in Tehran: inside quiet hours despite looking like evening."""
    utc_moment = datetime(2026, 10, 13, 19, 30, tzinfo=UTC)
    local = to_user_local(utc_moment, "Asia/Tehran")
    assert is_within_quiet_hours(local.time()) is True


# ---------------------------------------------------------------------------
# Deferral past quiet hours
# ---------------------------------------------------------------------------


def test_send_outside_quiet_hours_is_not_deferred():
    utc_moment = datetime(2026, 10, 10, 4, 30, tzinfo=UTC)  # 08:00 Tehran
    assert defer_past_quiet_hours(utc_moment, "Asia/Tehran") == utc_moment


def test_late_evening_send_is_deferred_to_next_morning():
    # 23:00 Tehran Tuesday -> 07:30 Tehran Wednesday (04:00 UTC)
    utc_moment = datetime(2026, 10, 13, 19, 30, tzinfo=UTC)
    deferred = defer_past_quiet_hours(utc_moment, "Asia/Tehran")
    assert deferred == datetime(2026, 10, 14, 4, 0, tzinfo=UTC)
    local = to_user_local(deferred, "Asia/Tehran")
    assert (local.hour, local.minute) == (7, 30)


def test_early_morning_send_is_deferred_to_same_morning():
    # 06:00 Tehran Saturday -> 07:30 Tehran Saturday (04:00 UTC)
    utc_moment = datetime(2026, 10, 10, 2, 30, tzinfo=UTC)
    deferred = defer_past_quiet_hours(utc_moment, "Asia/Tehran")
    assert deferred == datetime(2026, 10, 10, 4, 0, tzinfo=UTC)


def test_deferred_time_is_always_utc_and_never_earlier():
    utc_moment = datetime(2026, 10, 13, 21, 0, tzinfo=UTC)  # 00:30 Tehran
    deferred = defer_past_quiet_hours(utc_moment, "Asia/Tehran")
    assert deferred.tzinfo is UTC
    assert deferred > utc_moment


# ---------------------------------------------------------------------------
# Jalali-week scheduling (Saturday = 0 ... Friday = 6)
# ---------------------------------------------------------------------------


def test_next_saturday_0800_from_midweek():
    # Wednesday 2026-10-07 12:00 Tehran -> Saturday 2026-10-10 08:00 Tehran
    now = datetime(2026, 10, 7, 8, 30, tzinfo=UTC)
    nxt = compute_next_occurrence(now, "Asia/Tehran", jalali_weekday=0, local_time=time(8, 0))
    assert nxt == datetime(2026, 10, 10, 4, 30, tzinfo=UTC)


def test_next_tuesday_1900():
    now = datetime(2026, 10, 7, 8, 30, tzinfo=UTC)  # Wednesday
    nxt = compute_next_occurrence(now, "Asia/Tehran", jalali_weekday=3, local_time=time(19, 0))
    local = to_user_local(nxt, "Asia/Tehran")
    assert local.weekday() == 1  # Python Tuesday
    assert (local.hour, local.minute) == (19, 0)
    assert nxt > now


def test_occurrence_already_passed_today_rolls_to_next_week():
    # Saturday 2026-10-10 09:00 Tehran, weekly plan time was 08:00 -> next Saturday
    now = datetime(2026, 10, 10, 5, 30, tzinfo=UTC)
    nxt = compute_next_occurrence(now, "Asia/Tehran", jalali_weekday=0, local_time=time(8, 0))
    assert nxt == datetime(2026, 10, 17, 4, 30, tzinfo=UTC)


def test_invalid_jalali_weekday_is_rejected():
    now = datetime(2026, 10, 7, 8, 30, tzinfo=UTC)
    with pytest.raises(ValueError, match="weekday"):
        compute_next_occurrence(now, "Asia/Tehran", jalali_weekday=7, local_time=time(8, 0))
