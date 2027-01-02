# Clinic Booking – project instructions

## Project
A clinic appointment booking web app with two roles. Patients register, view doctors, book, view, cancel and reschedule appointments. Staff view each day's appointments, mark attendance, and manage doctors and their working hours.
Built as a one-week, AI-assisted SDLC project. Sample data only: the staff account, doctors and working hours are seeded; patients register themselves.

## Key documents
- `docs/REQUIREMENTS_AND_DESIGN.md`: user stories with acceptance criteria, non-functional requirements, screens, data model, architecture, API endpoints. The source of truth for what to build.
- `docs/DECISIONS.md`: decisions D1–D10 and their reasons. Don't reopen a decision without asking.
- `docs/PLAN.md`: build phases and progress (imported below).
- `docs/AI_LOG.md`: my log of AI usage. Only I edit it.

@docs/PLAN.md

## Stack
- Backend: Python, FastAPI, SQLAlchemy, Alembic migrations
- Database: PostgreSQL (Docker locally, Render in production)
- Frontend: React, Vite, Tailwind (Vercel in production)
- Auth: bcrypt password hashing, JWT (60 minutes) sent as a Bearer token
- Tests: pytest, against a real PostgreSQL database

## Commands
PowerShell, from the repository root. Needs Docker Desktop, Python 3.13 and Node 22.13 or later. Copy each `.env.example` to `.env` first.

- Databases: `docker compose up -d --wait` (development on port 5433, tests on 5434); stop with `docker compose down`
- Backend, from `backend/` with the venv active (`.\.venv\Scripts\Activate.ps1`):
  - Install: `python -m pip install -r requirements.txt`
  - Migrate: `alembic upgrade head`
  - Sample data: `python seed.py`
  - Run: `uvicorn app.main:app --reload` (http://127.0.0.1:8000)
  - Tests: `python -m pytest`
  - One test: `python -m pytest tests/test_seed.py::test_seed_twice_changes_nothing`
  - New migration: `alembic revision --autogenerate -m "..."`, then review the file
  - Lint and format: `ruff check .` and `ruff format .`
- Frontend, from `frontend/`:
  - Install: `npm install`
  - Run: `npm run dev` (http://localhost:5173)
  - Lint and build: `npm run lint` and `npm run build`

## How we work
- One Jira story at a time (CB-3 to CB-13), in the order in `docs/PLAN.md`.
- Plan first: propose a plan and wait for my approval before changing code.
- Every acceptance criterion of the story gets at least one test. Run the tests before saying a story is done.
- Keep changes small and focused on the current story.
- Commit messages: `feat(CB-6): ...`, `fix(CB-6): ...`, `test(CB-6): ...`, `docs: ...`. I review before committing.
- Update the progress table in `docs/PLAN.md` when a phase is complete.

## Rules
- Never read, print or edit `.env` files, and never put secrets in code, logs or Git.
- Don't add features, endpoints, columns or screens that no story needs. Ask first.
- Never edit a migration that has already been applied; create a new one.
- Never delete, skip or weaken a test to make it pass. Fix the code, or tell me the test is wrong.
- Don't push to GitHub, and don't change `docs/DECISIONS.md` or `docs/AI_LOG.md`, unless I ask.
- If a requirement is unclear or conflicts with the code, stop and ask.

## Domain rules to remember
- Clinic timezone is Asia/Kolkata. Work out "today" and "past" in clinic time, never server time.
- Slots are 30 minutes and start on :00 or :30. Patients can book from now up to 30 days ahead.
- Double booking is prevented by partial unique indexes in PostgreSQL (D8); application checks only give clearer messages.
- The patient's identity comes from the token, never the request body. Check ownership first; another patient's appointment returns the same 404 as a missing one.
- Status changes lock the appointment row first (D9). Completed and no-show can switch; nothing goes back to booked.
- Weekdays are 0 = Monday to 6 = Sunday; calculate them in Python, not PostgreSQL.