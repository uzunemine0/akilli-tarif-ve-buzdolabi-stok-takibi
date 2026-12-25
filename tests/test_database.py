from unittest.mock import patch
from sqlalchemy.orm import Session

from src.infrastructure.database import get_db, init_db


def test_init_db():
    with patch("src.infrastructure.database.Base.metadata.create_all") as mock_create:
        init_db()
        mock_create.assert_called_once()


def test_get_db_yields_and_closes_session():
    gen = get_db()
    db = next(gen)
    assert isinstance(db, Session)

    with patch.object(db, "close") as mock_close:
        try:
            next(gen)
        except StopIteration:
            pass
        mock_close.assert_called_once()