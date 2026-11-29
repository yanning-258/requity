from datetime import date, datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from typing import Literal
from decimal import Decimal


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )


class ResearchRequest(Contract):
    ticker: str
    as_of: date | None = None

    @field_validator("ticker")  # type check content for the above ticker field
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        ticker = value.strip().upper()

        if not ticker:
            raise ValueError("ticker must not be empty")

        return ticker


class Citation(Contract):
    source_type: Literal["filing", "xbrl", "market_data", "news"]
    source_id: str
    url: HttpUrl
    section: str | None = None
    quote: str | None = None


class Claim(Contract):
    text: str
    citations: list[Citation] = Field(min_length=1)
    agent: str


class FinancialMetric(Contract):
    name: str
    value: Decimal
    unit: str
    period_end: date
    fiscal_period: Literal["FY", "Q1", "Q2", "Q3", "Q4"]
    citation: Citation


class ResearchReport(Contract):
    ticker: str
    generated_at: datetime
    summary: str
    claims: list[Claim]
    metrics: list[FinancialMetric]
    warnings: list[str] = Field(default_factory=list)
