"""Run integration writes inside rollback-only transactions on the existing schema."""
import os
os.environ["APP_ENV"] = "testing"
os.environ.setdefault("FOOD_VISION", "off")  # the local photo classifier loads ~430 MB; tests fake it (test_food_vision.py)
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import Session
import database
from tests.client import app


def pytest_configure(config):
    # bcrypt at the production cost (12 rounds) takes ~0.4 s per hash and ~0.3 s per check, and nearly every test signs up
    # and logs in. 4 rounds (the minimum) keeps real bcrypt hashes while the API code stays unchanged.
    from routers.auth import pwd_context
    pwd_context.update(bcrypt__rounds=4)
    # datetime.utcnow/utcfromtimestamp are going away; our own code uses timeutil.utcnow. Libraries may still warn.
    config.addinivalue_line("filterwarnings", r"error:datetime\.datetime\.utc:DeprecationWarning:(models|database|timeutil|routers|services|flask_app|scripts|tests|test_\w+|conftest)(\..*)?$")


@pytest.fixture
def tmp_path():
    # pytest's own tmp_path also tries to make a "current" symlink each time; on some Windows machines that call takes
    # ~30 s (seen on the Google sign-in and erasure tests). A plain temporary folder gives each test the same empty Path.
    with tempfile.TemporaryDirectory(prefix="trackcal-test-", ignore_cleanup_errors=True) as folder:
        yield Path(folder)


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
