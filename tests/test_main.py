from unittest.mock import patch
from fastapi.testclient import TestClient

from src.api.main import app, startup


def test_startup_calls_init_db():
    with patch("src.api.main.init_db") as mock_init:
        startup()
        mock_init.assert_called_once()


def test_home_and_health():
    client = TestClient(app)

    home_res = client.get("/")
    assert home_res.status_code == 200
    assert home_res.json()["status"] == "success"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"