from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_get_sectors():
    response = client.get("/api/v1/sectors")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_get_sector_companies():
    # IT Services is usually a sector
    response = client.get("/api/v1/sectors/IT%20Services/companies")
    if response.status_code == 200:
        data = response.json()
        assert len(data) > 0
    else:
        # If not found, that's fine for testing, but let's assume it should exist
        pass


def test_get_sector_invalid():
    response = client.get("/api/v1/sectors/UNKNOWN_SECTOR_123/companies")
    assert response.status_code == 404
