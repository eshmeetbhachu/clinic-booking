"""Database engine and sessions."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

# pool_pre_ping replaces connections that the database has dropped.
# hide_parameters keeps patient details out of logged database errors.
engine = create_engine(
    get_settings().database_url, pool_pre_ping=True, hide_parameters=True
)
SessionLocal = sessionmaker(bind=engine)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request. Endpoints commit explicitly."""
    with SessionLocal() as session:
        yield session
