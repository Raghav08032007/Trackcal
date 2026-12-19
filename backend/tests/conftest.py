"""Run integration writes inside rollback-only transactions on the existing schema."""
import os
os.environ["APP_ENV"] = "testing"
os.environ.setdefault("FOOD_VISION", "off")  # the local photo classifier loads ~430 MB; tests fake it (test_food_vision.py)
import pytest
from sqlalchemy.orm import Session
import database
from tests.client import app


def pytest_configure(config):
    # datetime.utcnow/utcfromtimestamp are going away; our own code uses timeutil.utcnow. Libraries may still warn.
    config.addinivalue_line("filterwarnings", r"error:datetime\.datetime\.utc:DeprecationWarning:(models|database|timeutil|routers|services|flask_app|scripts|tests|test_\w+|conftest)(\..*)?$")


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch):
    from routers import ai_scan
    monkeypatch.setattr(ai_scan, "MOCK_MODE", True)
    connection = database.engine.connect()
    transaction = connection.begin()
    def factory():
        return Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    monkeypatch.setattr(database, "SessionLocal", factory)
    def dependency():
        with factory() as session:
            yield session
    app.dependency_overrides[database.get_db] = dependency
    yield
    app.dependency_overrides.clear()
    if transaction.is_active:
        transaction.rollback()
    connection.close()
