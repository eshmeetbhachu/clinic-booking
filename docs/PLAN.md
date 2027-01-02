# Build Plan – Clinic Appointment Booking System

Stories and acceptance criteria are in [REQUIREMENTS_AND_DESIGN.md](REQUIREMENTS_AND_DESIGN.md), decisions in [DECISIONS.md](DECISIONS.md). Story status is tracked in Jira (project CB).

Each phase lists its goal, what is built, and how it is verified before moving on.

---

## Phase 0 – Project setup
**Goal:** A repository that both developers and Claude Code can work in consistently.
**Build:** Folder structure (`backend/`, `frontend/`, `docs/`), CLAUDE.md files, `.claude/` settings, rules, subagents, skills and hooks.
**Verify:** Claude Code loads the project instructions; the subagents and skills are listed and run.

## Phase 1 – Foundation
**Goal:** The backend, database and frontend run together locally.
**Build:**
- FastAPI app with health check, config from environment variables, consistent error format
- PostgreSQL in Docker; SQLAlchemy models for users, doctors, working hours, appointments
- First Alembic migration, including the double-booking constraints
- Seed script: one staff account, sample doctors and their weekly hours
- React + Vite + Tailwind app that calls the health check
**Verify:** `alembic upgrade head` creates the schema; seed data loads; the frontend shows the backend is reachable.

## Phase 2 – Accounts and login (CB-3, CB-4)
**Goal:** Patients can register; patients and staff can log in with the right access.
**Build:** Registration and login endpoints, bcrypt hashing, JWT with 60-minute expiry, role checks; register and login pages; protected routes in the frontend.
**Verify:** Tests for every acceptance criterion of CB-3 and CB-4, including duplicate email and patient-to-staff access being rejected.

## Phase 3 – Doctors and free slots (CB-5, CB-6 AC-7)
**Goal:** Patients can browse doctors and see their free slots.
**Build:** Doctors list endpoint; slot generation from weekly hours (30-minute slots, today to 30 days ahead, excluding past and booked slots); doctors page and slot picker.
**Verify:** Unit tests for slot generation (day off, past times, booked slots, 30-day limit); CB-5 tests.

## Phase 4 – Booking (CB-6)
**Goal:** Patients can book a free slot safely.
**Build:** Booking endpoint with checks in the defined order; database constraints as the final guard; booking confirmation in the UI with clear error messages.
**Verify:** Tests for all CB-6 criteria, including two simultaneous bookings of the same slot against PostgreSQL (exactly one succeeds).

## Phase 5 – Managing my appointments (CB-7, CB-8)
**Goal:** Patients can see and cancel their upcoming appointments.
**Build:** "My appointments" endpoint and page; cancel endpoint with ownership checked first; confirmation dialog.
**Verify:** Tests for CB-7 and CB-8, including another patient's appointment returning the same response as a missing one, and a cancelled slot becoming free again.

## Phase 6 – Staff day view (CB-10, CB-11)
**Goal:** Staff can run the day.
**Build:** Day schedule endpoint and page (defaults to today); status update endpoint (completed / no-show, corrections allowed, never back to booked).
**Verify:** Tests for CB-10 and CB-11, including marking too early and patients being blocked.

## Phase 7 – Further features (CB-13, CB-9, CB-12)
**Goal:** Complete the remaining stories in priority order, as time allows.
**Build:** Working-hours editor with the affected-bookings list; reschedule (same doctor); add and update doctors.
**Verify:** Tests for each story's acceptance criteria.

## Phase 8 – Review and hardening
**Goal:** Confidence that the code is correct, secure and clean.
**Build:** Full test run; code-reviewer and security-reviewer subagent reviews plus my own review; fixes.

Postponed from earlier stories:
- Logging out in one tab also ends the same session in duplicated tabs (CB-7)
- 500 responses carry CORS headers, so the browser shows the API's message instead of "We couldn't reach the clinic" (CB-3)
- After a failed submit, focus moves to the first invalid field (CB-3)
- Retry keeps keyboard focus while the page reloads its data (CB-5)
- The password length rule is defined once and shared by the API and `seed.py` (CB-3)
- Tests check `Cache-Control: no-store` on every logged-in endpoint, not only `/appointments/mine` (CB-7)
- To decide: a maximum name length (CB-3), and whether to handle a slow device clock delaying the on-screen session expiry (CB-7)

**Verify:** All tests pass; findings and fixes recorded in [CODE_REVIEW.md](CODE_REVIEW.md).

## Phase 9 – Deployment
**Goal:** The application is live and reproducible.
**Build:** Backend and database on Render, frontend on Vercel; environment variables configured; README with local setup and deployment steps.
**Verify:** A fresh clone runs by following the README; the deployed app passes a manual run-through of the main flows.

---

## Progress
| Phase | Status |
|---|---|
| 0 – Project setup | Done |
| 1 – Foundation | Done |
| 2 – Accounts and login | Done |
| 3 – Doctors and free slots | Done |
| 4 – Booking | Done |
| 5 – Managing my appointments | To do |
| 6 – Staff day view | To do |
| 7 – Further features | To do |
| 8 – Review and hardening | To do |
| 9 – Deployment | To do |

