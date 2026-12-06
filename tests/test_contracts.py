from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from requity.contracts import (
    Citation,
    Claim,
    Contract,
    FinancialMetric,
    ResearchReport,
    ResearchRequest,
)


class ExampleContract(Contract):
    name: str


def test_extra_field_rejected() -> None:
    with pytest.raises(ValidationError):
        ExampleContract.model_validate(
            {"name": "Apple", "unexpected": "value"}
        )  # create a fake contract with an extra field


def test_contract_is_immutable() -> None:
    contract = ExampleContract(name="Apple")

    with pytest.raises(ValidationError):
        contract.name = "Microsoft"  # type: ignore[misc]


def test_research_request_normalize_ticker() -> None:
    request = ResearchRequest(ticker="    aapl    ")

    assert request.ticker == "AAPL"


# test research request allows as of date
def test_research_request_allows_as_of_date() -> None:
    request = ResearchRequest(
        ticker="MSFT",
        as_of=date(2026, 1, 1),
    )

    assert request.as_of == date(2026, 1, 1)


# test research request rejects empty ticker
def test_research_request_rejects_empty_ticker() -> None:
    with pytest.raises(ValidationError):
        ResearchRequest(ticker="   ")


def test_citation_accepts_required_fields() -> None:
    citation = Citation(
        source_type="filing",
        source_id="0000320193-25-000079",
        url="https://www.sec.gov/Archives/edgar/data/320193/example",
    )
    assert citation.source_type == "filing"
    assert citation.source_id == "0000320193-25-000079"
    assert citation.section is None
    assert citation.quote is None


def test_citation_rejects_unknown_source_type() -> None:
    with pytest.raises(ValidationError):
        Citation(
            source_type="blog",
            source_id="article-123",
            url="https://example.com/article",
        )


def test_citation_requires_source_id() -> None:
    with pytest.raises(ValidationError):
        Citation.model_validate({"source_type": "filing", "url": "https://example.com/filing"})


def test_citation_requires_valid_url() -> None:
    with pytest.raises(ValidationError):
        Citation(
            source_type="news",
            source_id="news-123",
            url="definitely-not-a-url",
        )


def test_claim_accepts_citations() -> None:
    citation = Citation(
        source_type="filing",
        source_id="0000320193-25-000079",
        url="https://www.sec.gov/Archives/edgar/data/320193/example",
    )

    claim = Claim(
        text="Revenue increased year over year.",
        citations=[citation],
        agent="filings",
    )

    assert claim.citations == [citation]


def test_claim_requires_at_least_one_citation() -> None:
    with pytest.raises(ValidationError):
        Claim(
            text="Revenue increased year over year.",
            citations=[],
            agent="filings",
        )


def test_financial_metric_accepts_cited_decimal_value() -> None:
    citation = Citation(
        source_type="xbrl",
        source_id="Revenue-2025-FY",
        url="https://data.sec.gov/api/xbrl/companyfacts/example",
    )

    metric = FinancialMetric(
        name="Revenue",
        value="394328000000",
        unit="USD",
        period_end=date(2025, 9, 27),
        fiscal_period="FY",
        citation=citation,
    )

    assert metric.value == Decimal("394328000000")
    assert metric.fiscal_period == "FY"


def test_financial_metric_rejects_unknown_fiscal_period() -> None:
    citation = Citation(
        source_type="xbrl",
        source_id="Revenue-2025-FY",
        url="https://data.sec.gov/api/xbrl/companyfacts/example",
    )

    with pytest.raises(ValidationError):
        FinancialMetric(
            name="Revenue",
            value="394328000000",
            unit="USD",
            period_end=date(2025, 9, 27),
            fiscal_period="ANNUAL",
            citation=citation,
        )


def test_research_report_assembles_cited_findings() -> None:
    citation = Citation(
        source_type="filing",
        source_id="0000320193-25-000079",
        url="https://www.sec.gov/Archives/edgar/data/320193/example",
    )

    claim = Claim(
        text="Revenue increased year over year.",
        citations=[citation],
        agent="filings",
    )

    metric = FinancialMetric(
        name="Revenue",
        value=Decimal("394328000000"),
        unit="USD",
        period_end=date(2025, 9, 27),
        fiscal_period="FY",
        citation=citation,
    )

    report = ResearchReport(
        ticker="AAPL",
        generated_at=datetime(2026, 11, 29, tzinfo=UTC),
        summary="Apple reported higher annual revenue.",
        claims=[claim],
        metrics=[metric],
    )

    assert report.ticker == "AAPL"
    assert report.claims == [claim]
    assert report.metrics == [metric]
    assert report.warnings == []
