"""Prices as an assistant says them. People say toman; a model sometimes drops the word "thousand" or "million"."""

from typing import Annotated, Any

from pydantic import BeforeValidator, Field

LOWEST, HIGHEST = 10_000, 100_000_000  # toman for one course; 0 asks for free ones


def _digits(value: Any) -> Any:
    """``"۵۰۰٬۰۰۰"`` as a number; anything that is not only a number stays as it is and is refused."""
    if isinstance(value, str):
        digits = "".join(c for c in value if c not in " ,،٬_")
        return int(digits) if digits.isdecimal() else value
    return value


Toman = Annotated[
    int | None,
    BeforeValidator(_digits),
    Field(description="Toman as a whole number, with every zero: 500 thousand toman is 500000. Not rials."),
]


def _number(toman: int, million: str, thousand: str, joint: str) -> str:
    millions, rest = divmod(toman, 1_000_000)
    thousands, ones = divmod(rest, 1_000)
    parts = [f"{millions:,} {million}"] * bool(millions) + [f"{thousands} {thousand}"] * bool(thousands)
    return joint.join(parts + [str(ones)] * bool(ones or not parts))


def in_words(toman: int) -> str:
    """500000 is ``500 thousand toman (۵۰۰ هزار تومان)``."""
    persian = _number(toman, "میلیون", "هزار", " و ").translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"))
    return f"{_number(toman, 'million', 'thousand', ' ')} toman ({persian} تومان)"


def check_price(toman: int | None) -> str | None:
    """What to send instead, or None when the amount can be the price of a course."""
    if not toman or LOWEST <= toman <= HIGHEST:
        return None
    return (
        f"{in_words(toman)} cannot be the price of a course. Send toman with every zero, for example 500000 for "
        "500 thousand toman; if the amount was in rials, divide it by 10."
    )
