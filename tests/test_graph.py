from requity.contracts import ResearchRequest
from requity.graph import run_research


def test_graph_returns_placeholder_report() -> None:
    report = run_research(ResearchRequest(ticker="aapl"))

    assert report.ticker == "AAPL"
    assert report.claims == []
    assert report.metrics == []
