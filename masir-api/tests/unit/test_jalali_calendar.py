"""
Unit tests for Jalali calendar calculations, Saturday start, and occasion detection.
"""

from datetime import date, timedelta

import jdatetime
import pytest

from masir_api.utils.jalali import (
    detect_occasion,
    get_jalali_week_bounds,
    get_jalali_week_info,
    get_saturday_offset,
    get_week_saturday_and_friday,
    parse_jalali_week_code,
)


def test_saturday_is_first_day_of_week():
    """Verify Saturday has offset 0 and Friday has offset 6."""
    # Find a Saturday
    sample = date(2026, 10, 10)  # 2026-10-10 is Saturday
    assert sample.weekday() == 5  # Python Saturday
    assert get_saturday_offset(sample) == 0

    sunday = sample + timedelta(days=1)
    assert get_saturday_offset(sunday) == 1

    friday = sample + timedelta(days=6)
    assert get_saturday_offset(friday) == 6


def test_week_bounds_always_saturday_to_friday():
    """Verify any date in the week resolves to the same Saturday and Friday."""
    saturday = date(2026, 10, 10)
    friday = date(2026, 10, 16)

    for day_offset in range(7):
        current_day = saturday + timedelta(days=day_offset)
        sat_res, fri_res = get_week_saturday_and_friday(current_day)
        assert sat_res == saturday
        assert fri_res == friday
        assert (fri_res - sat_res).days == 6


def test_jalali_week_code_formatting_and_parsing():
    """Verify format YYYY-Www and bidirectional parsing."""
    year, week_num, code = get_jalali_week_info(date(2026, 10, 10))
    assert code.startswith(f"{year}-W")
    assert f"{week_num:02d}" in code

    parsed_year, parsed_week = parse_jalali_week_code(code)
    assert parsed_year == year
    assert parsed_week == week_num


def test_get_jalali_week_bounds_roundtrip():
    """Verify week bounds start on Saturday and end on Friday."""
    year = 1405
    week_num = 28
    sat, fri = get_jalali_week_bounds(year, week_num)

    # Verify Saturday and Friday
    assert get_saturday_offset(sat) == 0
    assert get_saturday_offset(fri) == 6
    assert (fri - sat).days == 6

    # Verify Jalali week info for that Saturday returns the same year and week
    calc_year, calc_week, code = get_jalali_week_info(sat)
    assert calc_year == year
    assert calc_week == week_num
    assert code == f"{year}-W{week_num:02d}"


def test_detect_nowruz_occasion():
    """Verify Farvardin 1-13 triggers Nowruz suggestion."""
    # Farvardin 1, 1405
    j_nowruz = jdatetime.date(1405, 1, 5)
    g_nowruz = j_nowruz.togregorian()

    occasion = detect_occasion(g_nowruz, g_nowruz + timedelta(days=6))
    assert occasion is not None
    assert occasion["reason"] == "nowruz"
    assert occasion["suggested_capacity"] == 25


def test_detect_exams_occasion():
    """Verify Dey triggers academic exam suggestion."""
    # Dey 15, 1405
    j_dey = jdatetime.date(1405, 10, 15)
    g_dey = j_dey.togregorian()

    occasion = detect_occasion(g_dey, g_dey + timedelta(days=6))
    assert occasion is not None
    assert occasion["reason"] == "exams"
    assert occasion["suggested_capacity"] == 25


def test_invalid_week_number_raises_value_error():
    """Verify invalid week numbers are rejected."""
    with pytest.raises(ValueError):
        get_jalali_week_bounds(1405, 0)

    with pytest.raises(ValueError):
        get_jalali_week_bounds(1405, 54)

    with pytest.raises(ValueError):
        parse_jalali_week_code("1405-W00")


def test_every_week_has_one_code_that_leads_back_to_it():
    """1406 begins on a Sunday, so its first week starts in Esfand 1405."""
    assert get_jalali_week_info(date(2027, 3, 21))[2] == "1406-W01"
    day = date(2024, 1, 1)
    while day < date(2031, 1, 1):
        year, week, _ = get_jalali_week_info(day)
        saturday, friday = get_jalali_week_bounds(year, week)
        assert saturday <= day <= friday
        day += timedelta(days=1)
