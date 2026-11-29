import json
from pathlib import Path

from requity.contracts import ResearchReport, ResearchRequest


SCHEMAS_DIR = Path("schemas")


def test_research_request_schema_matches_snapshot() -> None:
    expected = json.loads((SCHEMAS_DIR / "research_request.json").read_text(encoding="utf-8"))

    assert ResearchRequest.model_json_schema() == expected


def test_research_report_schema_matches_snapshot() -> None:
    expected = json.loads((SCHEMAS_DIR / "research_report.json").read_text(encoding="utf-8"))

    assert ResearchReport.model_json_schema() == expected
