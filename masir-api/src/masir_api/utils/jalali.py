"""
Jalali (Solar Hijri) calendar utility for Masir.

Features:
- Saturday-first weekly calendar calculations (per Iranian business week: Shanbeh to Jomeh)
- Week code format: 'YYYY-Www' (e.g. '1405-W28')
- Gregorian <-> Jalali seamless conversions via jdatetime
- Iranian holiday & occasion detection (Nowruz, Ramadan, university exam periods)
- Automated busy period recommendations
"""

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import jdatetime


def today_in_tehran() -> date:
    """The date shown by the planner, independent of the host timezone."""
    return datetime.now(ZoneInfo("Asia/Tehran")).date()


def gregorian_to_jalali(d: date) -> jdatetime.date:
    """Convert Python standard date to Jalali date."""
    return jdatetime.date.fromgregorian(date=d)


def jalali_to_gregorian(jd: jdatetime.date) -> date:
    """Convert Jalali date to Python standard date."""
    gregorian: date = jd.togregorian()
    return gregorian


def get_saturday_offset(d: date) -> int:
    """
    Get the number of days since the most recent Saturday.
    In Python datetime: Monday=0, Tuesday=1, Wednesday=2, Thursday=3, Friday=4, Saturday=5, Sunday=6.
    Offset: Saturday=0, Sunday=1, Monday=2, Tuesday=3, Wednesday=4, Thursday=5, Friday=6.
    """
    return (d.weekday() + 2) % 7


def get_week_saturday_and_friday(d: date) -> tuple[date, date]:
    """Get the Saturday (start) and Friday (end) of the week containing date d."""
    offset = get_saturday_offset(d)
    saturday = d - timedelta(days=offset)
    friday = saturday + timedelta(days=6)
    return saturday, friday


def get_jalali_week_info(d: date) -> tuple[int, int, str]:
    """
    Calculate the Jalali week year, week number (1-53), and week code for a given date.

    A week is identified by its starting Saturday.
    Week 1 of a Jalali year is the week containing Farvardin 1 (starting on the Saturday on/before Farvardin 1).
    """
    saturday, friday = get_week_saturday_and_friday(d)
    # The week that contains Farvardin 1 is week 1 of the new year, also when its Saturday is still in Esfand.
    year = gregorian_to_jalali(friday).year
    first_saturday, _ = get_week_saturday_and_friday(jdatetime.date(year, 1, 1).togregorian())
    week_number = (saturday - first_saturday).days // 7 + 1

    week_code = f"{year}-W{week_number:02d}"
    return year, week_number, week_code


def parse_jalali_week_code(week_code: str) -> tuple[int, int]:
    """
    Parse 'YYYY-Www' into (year, week_number).
    Example: '1405-W28' -> (1405, 28)
    """
    parts = week_code.split("-W")
    if len(parts) != 2:
        raise ValueError(f"Invalid Jalali week code format: '{week_code}'. Expected 'YYYY-Www'.")
    year = int(parts[0])
    week_num = int(parts[1])
    if week_num < 1 or week_num > 53:
        raise ValueError(f"Week number must be between 1 and 53, got {week_num}.")
    return year, week_num


def get_jalali_week_bounds(year: int, week_number: int) -> tuple[date, date]:
    """
    Get Gregorian Saturday (start) and Friday (end) for a given Jalali year and week number.
    """
    if week_number < 1 or week_number > 53:
        raise ValueError(f"Week number must be between 1 and 53, got {week_number}.")

    farvardin_1 = jdatetime.date(year, 1, 1)
    farvardin_1_g = farvardin_1.togregorian()
    offset = get_saturday_offset(farvardin_1_g)
    first_saturday = farvardin_1_g - timedelta(days=offset)

    saturday = first_saturday + timedelta(weeks=week_number - 1)
    friday = saturday + timedelta(days=6)
    return saturday, friday


def detect_occasion(start_d: date, end_d: date) -> dict[str, Any] | None:
    """
    Detect Iranian cultural holidays and academic seasons that warrant a busy period recommendation.

    Occasions detected:
    - Nowruz: Farvardin 1 to 13 (Persian New Year) -> Suggested 0% or 25% capacity
    - Ramadan: Approx month of Ramadan -> Suggested 50% capacity
    - Exam periods: Dey (Jan) and Khordad (June) -> Suggested 25% or 50% capacity
    """
    j_start = gregorian_to_jalali(start_d)
    j_end = gregorian_to_jalali(end_d)

    # 1. Nowruz detection: Farvardin 1 through 13
    if (j_start.month == 1 and j_start.day <= 13) or (j_end.month == 1 and j_end.day <= 13):
        return {
            "reason": "nowruz",
            "name_fa": "تعطیلات نوروز",
            "name_en": "Nowruz Holidays",
            "suggested_capacity": 25,
            "description": "تعطیلات سال نو و نوروز باستانی",
        }

    # 2. Academic Exams detection (Dey: Month 10, Khordad: Month 3)
    if j_start.month == 10 or j_end.month == 10:
        return {
            "reason": "exams",
            "name_fa": "فصل امتحانات دی‌ماه",
            "name_en": "Winter Semester Exams",
            "suggested_capacity": 25,
            "description": "فصل امتحانات پایان ترم دانشگاه‌ها و مدارس",
        }

    if j_start.month == 3 or j_end.month == 3:
        return {
            "reason": "exams",
            "name_fa": "فصل امتحانات خردادماه",
            "name_en": "Spring Semester Exams",
            "suggested_capacity": 25,
            "description": "فصل امتحانات پایان ترم دوم دانشگاه‌ها و مدارس",
        }

    # 3. Ramadan detection (for 1404/1405: approx Farvardin/Ordibehesht or Esfand)
    # 1404 Ramadan: approx March-April; 1405: approx Feb-March (Esfand/Farvardin)
    if j_start.year in (1404, 1405) and j_start.month in (12, 1):
        return {
            "reason": "ramadan",
            "name_fa": "ماه مبارک رمضان",
            "name_en": "Holy Month of Ramadan",
            "suggested_capacity": 50,
            "description": "ماه رمضان با کاهش ساعات مطالعه و تمرکز",
        }

    return None
