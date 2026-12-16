"""Official labour market rates by quarter, as their publisher gives them."""

from datetime import datetime

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from masir_api.database import ApiBase


class LabourFigure(ApiBase):
    __tablename__ = "labour_figures"

    indicator: Mapped[str] = mapped_column(String(20), primary_key=True)
    period: Mapped[str] = mapped_column(String(6), primary_key=True)
    percent: Mapped[float] = mapped_column(Float)
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
