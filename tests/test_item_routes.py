from datetime import date
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.domain.models import FridgeItem
from src.infrastructure.database import get_db
from src.api.item_routes import router, tarih_donustur, miktar_donustur


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    FridgeItem.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(router)
    test_app.dependency_overrides[get_db] = override_get_db

    with TestClient(test_app) as test_client:
        yield test_client


def test_tarih_donustur_valid_and_invalid():
    assert tarih_donustur("26.11.2027") == date(2027, 11, 26)
    assert tarih_donustur("2027-11-26") == date(2027, 11, 26)
    assert tarih_donustur(" 26/11/2027 ") == date(2027, 11, 26)

    with pytest.raises(HTTPException) as exc:
        tarih_donustur("gecersiz-tarih")
    assert exc.value.status_code == 422


def test_miktar_donustur_valid_and_invalid():
    assert miktar_donustur("1,5") == 1.5
    assert miktar_donustur(" 2.5 ") == 2.5

    for invalid in ["0", "-3", "abc"]:
        with pytest.raises(HTTPException) as exc:
            miktar_donustur(invalid)
        assert exc.value.status_code == 422


def test_add_and_list_items(client):
    res = client.post(
        "/items/",
        params={
            "name": "Süt",
            "category": "Süt Ürünleri",
            "quantity": "1,5",
            "unit": "L",
            "price_tl": 45.0,
            "expiration_date": "30.12.2026",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Süt"
    assert "item_id" in data

    list_res = client.get("/items/")
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 1
    assert items[0]["name"] == "Süt"


def test_update_item_and_not_found(client):
    res = client.post(
        "/items/",
        params={
            "name": "Peynir",
            "category": "Kahvaltılık",
            "quantity": "1",
            "unit": "kg",
            "price_tl": 120.0,
            "expiration_date": "2026-12-28",
        },
    )
    item_id = res.json()["item_id"]

    update_res = client.put(
        f"/items/{item_id}",
        params={
            "name": "Beyaz Peynir",
            "category": "Süt Ürünleri",
            "quantity": "2,5",
            "unit": "adet",
            "price_tl": 150.0,
            "expiration_date": "31.12.2026",
        },
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["name"] == "Beyaz Peynir"
    assert updated["quantity"] == 2.5
    assert updated["price_tl"] == 150.0

    not_found = client.put("/items/9999", params={"name": "Yok"})
    assert not_found.status_code == 404


def test_consume_and_waste_item(client):
    res = client.post(
        "/items/",
        params={
            "name": "Domates",
            "category": "Sebze",
            "quantity": "1",
            "unit": "kg",
            "price_tl": 30.0,
            "expiration_date": "2026-12-29",
        },
    )
    item_id = res.json()["item_id"]

    consume_res = client.patch(f"/items/{item_id}/consume")
    assert consume_res.status_code == 200
    assert consume_res.json()["is_consumed"] is True

    waste_res = client.patch(f"/items/{item_id}/waste")
    assert waste_res.status_code == 200
    assert waste_res.json()["is_wasted"] is True

    assert client.patch("/items/9999/consume").status_code == 404
    assert client.patch("/items/9999/waste").status_code == 404


def test_delete_item_and_not_found(client):
    res = client.post(
        "/items/",
        params={
            "name": "Ekmek",
            "category": "Fırın",
            "quantity": "1",
            "unit": "adet",
            "price_tl": 10.0,
            "expiration_date": "2026-12-27",
        },
    )
    item_id = res.json()["item_id"]

    del_res = client.delete(f"/items/{item_id}")
    assert del_res.status_code == 200

    assert client.delete(f"/items/{item_id}").status_code == 404