"""Shared fixtures. Tests run against a separate, real PostgreSQL database."""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, make_url
from sqlalchemy.orm import Session

from app import clock
from app.config import BACKEND_DIR, get_settings
from app.db import get_db
from app.main import app
from tests.helpers import NOW


def get_test_database_url() -> str:
    """The test database URL. Stops if it could be a database worth keeping."""
    settings = get_settings()
    if not settings.test_database_url:
        pytest.exit("Set TEST_DATABASE_URL first (see .env.example).", returncode=1)

    test_url = make_url(settings.test_database_url)
    dev_url = make_url(settings.database_url)
    same_database = (test_url.host, test_url.port, test_url.database) == (
        dev_url.host,
        dev_url.port,
        dev_url.database,
    )
    if same_database or not (test_url.database or "").endswith("_test"):
        pytest.exit(
            "TEST_DATABASE_URL must name a separate database ending in _test, "
            "because the tests delete everything in it.",
            returncode=1,
        )
    return settings.test_database_url


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """The test database, rebuilt with the real migrations once per test run."""
    engine = create_engine(get_test_database_url())
    config = Config(BACKEND_DIR / "alembic.ini")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")
        command.upgrade(config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """A session whose changes are all undone after the test, even if committed."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """Calls the API, which uses the test's own session."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def set_time(monkeypatch):
    """Stops the clock at NOW. Call the result to move it to another moment."""

    def set_to(moment):
        monkeypatch.setattr(clock, "now", lambda: moment)

    set_to(NOW)
    return set_to
