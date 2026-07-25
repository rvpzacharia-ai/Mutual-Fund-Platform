from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_get_screener_valid():
    response = client.get("/api/v1/screener?min_roe=15")
    assert response.status_code == 200
    data = response.json()
    for row in data:
        if row.get("return_on_equity_pct") is not None:
            assert float(row["return_on_equity_pct"]) >= 15.0


def test_get_screener_invalid():
    response = client.get("/api/v1/screener?min_roe=5000")
    assert response.status_code == 400
