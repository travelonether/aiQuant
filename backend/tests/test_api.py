"""API tests using FastAPI's TestClient."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "aiQuant"


def test_analyze_defaults():
    resp = client.get("/api/analyze")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ticker"] == "AAPL"
    assert body["params"]["short_window"] == 20
    assert len(body["series"]) == body["params"]["days"]
    assert len(body["backtest"]["equity_curve"]) == body["params"]["days"]


def test_analyze_custom_ticker():
    resp = client.get("/api/analyze", params={"ticker": "msft", "short": 10, "long": 30, "days": 250})
    assert resp.status_code == 200
    body = resp.json()
    assert body["ticker"] == "MSFT"
    assert body["params"]["days"] == 250


def test_analyze_invalid_windows():
    resp = client.get("/api/analyze", params={"short": 60, "long": 30})
    assert resp.status_code == 422
