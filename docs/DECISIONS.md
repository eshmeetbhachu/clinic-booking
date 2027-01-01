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

## D3 – Shortening working hours keeps existing bookings (2027-01-01)
**Options:** (1) keep bookings and warn staff, (2) reject the change, (3) cancel affected bookings automatically
**Chosen:** 1
**Why:** Nothing is cancelled silently. Rejecting could leave staff stuck (they have no cancel/reschedule story), and auto-cancelling would remove patients' appointments without telling them.
**Trade-off:** Some appointments may sit outside a doctor's new hours until staff deal with them; staff need to see which ones are affected.

## D4 – Working hours are weekly, one range per day (2027-01-01)
**Options:** (1) weekly, one range per day, (2) weekly, several ranges per day, (3) hours per specific date
**Chosen:** 1
**Why:** Smallest to build and test within the timeline, and simple for staff to fill in.
**Trade-off:** No lunch breaks or one-off leave days. Several ranges per day is the next improvement.

## D5 – Staff can correct completed ↔ no-show, but not revert to booked (2027-01-01)
**Options:** (1) switch between completed and no-show, (2) status is final once set
**Chosen:** 1
**Why:** Fixes misclicks with one simple rule, so records stay accurate. Not allowing a return to "booked" keeps the status flow simple and safe.
**Trade-off:** A genuine mistake to "booked" can't be undone in the app.

## D6 – bcrypt for passwords, 60-minute sessions (2027-01-01)
**Options:** bcrypt or Argon2 for hashing
**Chosen:** bcrypt, with sessions that expire after 60 minutes
**Why:** A standard, well-supported choice that I've used before (Antier project). Short sessions limit the damage if a token leaks.
**Trade-off:** Argon2 is newer and slightly stronger; patients must log in again after an hour.