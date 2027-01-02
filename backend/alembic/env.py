"""Runs the migrations. Do not add an __init__.py here: it would hide the alembic package."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection, create_engine

from app.config import get_settings
from app.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not supported. Connect to a database.")

# The tests pass in a connection to the test database.
test_connection = config.attributes.get("connection")
if test_connection is not None:
    run_migrations(test_connection)
else:
    with create_engine(get_settings().database_url).connect() as connection:
        run_migrations(connection)
