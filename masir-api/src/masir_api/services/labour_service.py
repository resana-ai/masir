"""Iran's unemployment and participation rates by quarter.

The Statistical Centre of Iran measures them in its Labour Force Survey. Its own site does not answer from outside the
country, so they are read from ILOSTAT, which the International Labour Organization makes from the same survey.
"""

import csv
import io
import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from masir_api.database import session_scope
from masir_api.models import LabourFigure
from masir_api.schemas.role import LabourMarket, LabourQuarter
from masir_api.sources.http import Reader, Refused

INDICATORS = {"unemployment": "UNE_DEAP_SEX_AGE_RT", "participation": "EAP_DWAP_SEX_AGE_RT"}
ADDRESS = (
    "https://rplumber.ilo.org/data/indicator/?id={id}_Q&ref_area=IRN&sex=SEX_T&classif1=AGE_YTHADULT_YGE15"
    "&timefrom={year}&format=.csv&type=code"
)
SOURCE_URL = "https://ilostat.ilo.org/data/country-profiles/irn/"
EVERY = timedelta(days=7)
QUARTERS = 8


def read_rates(text: str, code: str) -> dict[str, float]:
    """Rows of the wanted series only: Iran, both sexes, 15 years and older."""
    found = {}
    for row in csv.DictReader(io.StringIO(text)):
        value = row.get("obs_value") or ""
        kind = (row.get("ref_area"), row.get("indicator"), row.get("sex"), row.get("classif1"))
        period = row.get("time") or ""
        wanted = kind == ("IRN", code, "SEX_T", "AGE_YTHADULT_YGE15") and re.fullmatch(r"\d{4}Q[1-4]", period)
        if wanted and re.fullmatch(r"\d{1,2}(\.\d+)?", value):
            found[period] = float(value)
    if not found:
        raise Refused("format", "The labour figures have another form")
    return found


async def refresh(make_reader: Callable[[], Reader] = Reader) -> bool:
    """Once a week. What was read before stays, with its day, when the service does not answer."""
    now = datetime.now(UTC)
    async with session_scope() as session:
        last = await session.scalar(select(func.max(LabourFigure.read_at)))
    if last and now - last < EVERY:
        return False
    reader = make_reader()
    try:
        rates = {
            name: read_rates((await reader.page(ADDRESS.format(id=code, year=now.year - 5))).text, code)
            for name, code in INDICATORS.items()
        }
    finally:
        await reader.aclose()
    async with session_scope() as session:
        for name, periods in rates.items():
            for period, percent in periods.items():
                await session.execute(
                    insert(LabourFigure)
                    .values(indicator=name, period=period, percent=percent, read_at=now)
                    .on_conflict_do_update(
                        index_elements=["indicator", "period"], set_={"percent": percent, "read_at": now}
                    )
                )
        await session.commit()
    return True


async def latest(session: AsyncSession) -> LabourMarket:
    rows = (await session.scalars(select(LabourFigure).order_by(LabourFigure.period.desc()).limit(QUARTERS * 2))).all()
    rates: dict[str, dict[str, float]] = {}
    for row in rows:
        rates.setdefault(row.period, {})[row.indicator] = row.percent
    quarters = [
        LabourQuarter(year=int(period[:4]), quarter=int(period[5]), **values)
        for period, values in sorted(rates.items(), reverse=True)
        if values.keys() == INDICATORS.keys()
    ]
    return LabourMarket(
        quarters=quarters[:QUARTERS], read_at=max((row.read_at for row in rows), default=None), source_url=SOURCE_URL
    )
