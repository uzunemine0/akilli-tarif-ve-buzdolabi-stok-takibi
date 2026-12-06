
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_parse_receipt_success():
    mock_service = MagicMock()
    mock_service.parse_receipt_line.return_value = {
        "product_name": "Sut",
        "category": "Sut Urunleri",
        "shelf_life_days": 5,
        "quantity": 1.0,
        "unit": "adet",
        "price_tl": 0.0,
    }

    with patch(
        "src.api.ai_routes.get_ai_service",
        return_value=mock_service,
    ):
        response = client.post(
            "/ai/parse-receipt",
            json={"receipt_text": "Sut 1L"},
        )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["product_name"] == "Sut"


def test_parse_receipt_bad_input():
    mock_service = MagicMock()
    mock_service.parse_receipt_line.side_effect = ValueError(
        "Gecersiz metin"
    )

    with patch(
        "src.api.ai_routes.get_ai_service",
        return_value=mock_service,
    ):
        response = client.post(
            "/ai/parse-receipt",
            json={"receipt_text": "test"},
        )

    assert response.status_code == 400


def test_generate_recipes_returns_max_four():
    mock_service = MagicMock()
    mock_service.generate_recipes.return_value = [
        {
            "title": f"Tarif {i}",
            "ingredients": ["Yumurta"],
            "steps": ["Pisir"],
        }
        for i in range(6)
    ]

    with patch(
        "src.api.ai_routes.get_ai_service",
        return_value=mock_service,
    ):
        response = client.post(
            "/ai/generate-recipes",
            json={"expiring_items": ["Yumurta"]},
        )

    assert response.status_code == 200
    assert len(response.json()) <= 4
