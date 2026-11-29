import json
from pathlib import Path

from pydantic import BaseModel

from requity.contracts import ResearchReport, ResearchRequest


SCHEMAS_DIR = Path("schemas")

CONTRACTS: dict[str, type[BaseModel]] = {
    "research_request": ResearchRequest,
    "research_report": ResearchReport,
}


def main() -> None:
    SCHEMAS_DIR.mkdir(exist_ok=True)

    for name, contract in CONTRACTS.items():
        schema = contract.model_json_schema()
        output_path = SCHEMAS_DIR / f"{name}.json"
        output_path.write_text(
            json.dumps(schema, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
