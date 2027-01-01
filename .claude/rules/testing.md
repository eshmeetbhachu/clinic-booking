---
paths:
  - "backend/tests/**/*.py"
---
# Testing rules
- Every acceptance criterion gets at least one test. Name tests after the story and criterion, e.g. test_cb6_ac2_slot_already_taken.
- Tests run against a real PostgreSQL test database, not SQLite, because the constraints depend on PostgreSQL.
- Control the current time in tests instead of depending on the real clock.
- Include a concurrency test: two simultaneous bookings of the same slot, exactly one succeeds.
- Never delete, skip or weaken a test to make it pass.