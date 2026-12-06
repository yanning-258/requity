from fastapi.testclient import TestClient

from requity.api import app


def test_health_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_research_returns_placeholder_report() -> None:
    client = TestClient(app)

    response = client.post(
        "/research",
        json={"ticker": "  aapl  "},
    )

    assert response.status_code == 200

    report = response.json()

    assert report["ticker"] == "AAPL"
    assert report["claims"] == []
    assert report["metrics"] == []
    assert report["warnings"] == ["Placeholder report; no external research has run."]


def test_research_request_requires_ticker() -> None:
    client = TestClient(app)

    response = client.post("/research", json={})

    assert response.status_code == 422


def test_each_request_receives_a_unique_run_id() -> None:
    client = TestClient(app)

    first_response = client.get("/health")
    second_response = client.get("/health")

    first_run_id = first_response.headers["X-Run-ID"]
    second_run_id = second_response.headers["X-Run-ID"]

    assert first_run_id != second_run_id
