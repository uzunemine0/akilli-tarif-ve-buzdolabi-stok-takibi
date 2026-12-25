from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.models import FridgeItem
from src.repositories.fridge_repository import FridgeRepository


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    FridgeItem.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_add_and_get_item(db_session):
    repo = FridgeRepository(db_session)
    added = repo.add_item(
        name="Süt",
        category="Süt Ürünleri",
        quantity=1.0,
        unit="L",
        expiration_date=date(2026, 12, 30),
        price_tl=45.0,
    )

    assert added.id is not None
    assert added.name == "Süt"

    fetched = repo.get_item_by_id(added.id)
    assert fetched is not None
    assert fetched.name == "Süt"
    assert repo.get_item_by_id(9999) is None


def test_get_all_and_active_items_sorted(db_session):
    repo = FridgeRepository(db_session)
    item_later = repo.add_item("Elma", "Meyve", 2.0, "kg", date(2026, 12, 31))
    item_sooner = repo.add_item("Yoğurt", "Süt Ürünleri", 1.0, "adet", date(2026, 12, 27))

    all_items = repo.get_all_items()
    assert [i.id for i in all_items] == [item_sooner.id, item_later.id]

    repo.mark_as_consumed(item_sooner.id)
    active_items = repo.get_active_items()
    assert [i.id for i in active_items] == [item_later.id]


def test_mark_as_consumed_and_wasted(db_session):
    repo = FridgeRepository(db_session)
    item1 = repo.add_item("Peynir", "Kahvaltılık", 0.5, "kg", date(2026, 12, 28))
    item2 = repo.add_item("Domates", "Sebze", 1.0, "kg", date(2026, 12, 29))

    consumed = repo.mark_as_consumed(item1.id)
    assert consumed is not None and consumed.is_consumed is True
    assert repo.mark_as_consumed(9999) is None

    wasted = repo.mark_as_wasted(item2.id)
    assert wasted is not None and wasted.is_wasted is True
    assert repo.mark_as_wasted(9999) is None

    assert repo.get_active_items() == []


def test_delete_item(db_session):
    repo = FridgeRepository(db_session)
    item = repo.add_item("Ekmek", "Fırın", 1.0, "adet", date(2026, 12, 26))

    assert repo.delete_item(item.id) is True
    assert repo.get_item_by_id(item.id) is None
    assert repo.delete_item(9999) is False