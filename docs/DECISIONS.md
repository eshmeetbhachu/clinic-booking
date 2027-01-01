# Decisions

## D1 – Staff accounts are seeded, not self-registered (2027-01-01)
**Options:** (A) seeded staff account, (B) separate admin role that creates staff
**Chosen:** A
**Why:** Nobody can register themselves as staff; costs little time.
**Trade-off:** No screen to add staff yet; a separate admin role is a future "Could" story.

## D2 – SQLAlchemy + Alembic instead of plain SQL (2027-01-01)
**Options:** (A) plain SQL with psycopg, (B) SQLAlchemy ORM + Alembic migrations
**Chosen:** B
**Why:** Tables are defined as Python models, and every schema change is a versioned migration, so the database history is tracked like code.
**Trade-off:** One more library to learn; the SQL runs behind the scenes, so I need to check the queries it generates.