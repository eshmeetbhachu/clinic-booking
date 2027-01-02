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

## D7 – A day off is stored as no working-hours row (2027-01-01)
**Options:** (1) no row for a day off, (2) an is_available flag on every weekday row
**Chosen:** 1
**Why:** Simpler, and avoids contradictory rows such as "not available, 09:00–13:00".
**Trade-off:** The "day off" state is implied by a missing row rather than stored explicitly.

## D8 – Double booking is prevented by the database (2027-01-01)
**Options:** (1) check in application code only, (2) partial unique indexes in PostgreSQL
**Chosen:** 2, inserting with `ON CONFLICT DO NOTHING` and working out the error message afterwards
**Why:** Two simultaneous requests can both pass a code check before either saves. A unique index on (doctor_id, start_time) and on (patient_id, start_time), only for booked appointments, makes the database reject the second one. Cancelled appointments are excluded, so freed slots can be booked again. With `ON CONFLICT DO NOTHING`, a clash saves nothing and raises no database error, so nothing about it reaches the PostgreSQL log.
**Trade-off:** Depends on PostgreSQL features (partial indexes and `ON CONFLICT`). When nothing is saved, the API needs a second query to tell the patient whether they already have an appointment then or the slot is taken.

## D9 – Status changes lock the appointment row (2027-01-01)
**Options:** (1) check status then update, (2) lock the row, check status, then update
**Chosen:** 2
**Why:** Cancelling, rescheduling and marking can hit the same appointment at the same moment. Without a lock, both requests could see "booked" and both change it.
**Trade-off:** A second request briefly waits for the first to finish.

## D10 – JWT stored in sessionStorage (2027-01-01)
**Options:** (1) sessionStorage, (2) localStorage, (3) memory only, (4) httpOnly cookie
**Chosen:** 1
**Why:** Survives a page refresh but is cleared when the tab closes, which suits shared clinic computers.
**Trade-off:** Scripts on the page could read it. An httpOnly cookie would be safer but needs cross-site cookie and CSRF setup, since the frontend and API are on different domains.

## D11 – Malformed JSON gets 422 before the login check (2027-01-02)
**Options:** (1) accept FastAPI's order, (2) add custom code that checks the login before the body is read
**Chosen:** 1
**Why:** Malformed JSON gets 422, or 400 if the text can't be decoded, before the login check, because FastAPI parses the body first. Nothing is saved or revealed; all readable requests still get 401 first.
**Trade-off:** "Login is always checked first" has one exception, for requests that can't be read at all.
