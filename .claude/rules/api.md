---
paths:
  - "backend/app/**/*.py"
---
# API rules
- Validate all input with Pydantic at the endpoint. Never trust the browser's checks.
- Return errors in the shared format: a code, a user-facing message and, for invalid input, a message per field. Use the status codes in the API endpoints section of the design doc (401, 403, 404, 409, 422).
- Take the current user from the token dependency, never from the request body.
- Check role first, then ownership. Another patient's appointment returns the same 404 as a missing one.
- Booking checks run in this order: past, too far ahead, doctor unavailable, patient's own overlap, slot taken.
- Use clinic time (Asia/Kolkata) through one shared helper for "now" and "today", so tests can control the time.
- Never log passwords, tokens or patient details.