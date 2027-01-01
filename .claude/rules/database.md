---
paths:
  - "backend/app/models/**/*.py"
  - "backend/alembic/**/*.py"
---
# Database rules
- Change the schema only through a new Alembic migration. Never edit a migration that has been applied.
- Follow the data model in the design doc exactly: no new tables or columns without asking.
- All timestamps are timestamptz.
- Keep the constraints from the design doc: partial unique indexes on (doctor_id, start_time) and (patient_id, start_time) for booked appointments, start times on :00 or :30, unique lowercase email, one working-hours row per doctor and weekday.
- Status changes lock the appointment row first (SELECT ... FOR UPDATE), then check, then update (D9).