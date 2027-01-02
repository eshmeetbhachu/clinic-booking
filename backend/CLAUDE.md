# Backend conventions

## Code
- Time: use `from app import clock`, then `clock.now()` or `clock.today()`. Don't import the functions directly, or tests can't replace `clock.now`.
- Errors: raise `AppError(status_code, code, message)` from `app/errors.py`. The handlers there produce the shared error format.
- Database: get the session from the `get_db` dependency and commit explicitly; nothing commits for you.
- Models: import every new model in `app/models/__init__.py`, or Alembic autogenerate won't see it.

## Tests
- `engine` rebuilds the test database with the real migrations once per run.
- `db` undoes each test's changes afterwards, even committed ones. `client` calls the API using that same session.
- CB-6's concurrency test needs two separate connections, so don't use `db` or `client` for it. Open two sessions from `engine`, commit for real, and delete the test's rows afterwards.
