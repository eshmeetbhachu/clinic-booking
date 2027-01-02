# AI Usage Log

## Entry 1 – 2027-01-01 – Requirements: stories and acceptance criteria
**Note:** Story IDs in this entry are from before the Jira renumbering; add 2 to get the current ID (for example, CB-4 is now CB-6).

**Tools:** Claude (chat, as a mentor/reviewer); Claude Code (opus 5.6) in plan mode
**Goal:** Turn my user stories into testable acceptance criteria, set priorities, and list non-functional requirements.

**What I did first (without AI):** Wrote 11 user stories (7 patient, 4 staff) and first-draft acceptance criteria for CB-4 (booking) and CB-6 (cancelling).

**Review in Claude chat:** Feedback pointed out missing cases: overlapping bookings for the same patient (CB-4 AC-6), cancelling an appointment whose time has passed (CB-6 AC-6), "no-show" as well as "completed" in CB-6 AC-4, and clear error messages for every failure. I added these.

**Prompt to Claude Code (summary):** Gave the project context, all 11 stories and my CB-4/CB-6 criteria. Asked it to critique them, propose criteria for the other stories, suggest priorities and list non-functional requirements, without rewriting my stories and without writing code. Asked for a plan before writing anything.

**Result:** Before planning, Claude Code asked 3 clarifying questions about gaps in my stories:
1. CB-11: what happens to existing bookings if a doctor's hours are shortened?
2. CB-11: how working hours should be modelled (this decides slot generation).
3. CB-9: can staff correct a wrongly set status?

**What I decided / changed:** 
- Chose to keep existing bookings and flag them to staff (D3), weekly hours with one range per day (D4), and allowing completed ↔ no-show corrections (D5).
- I hadn't thought about any of these three cases. They're now decisions D3–D5.

## Entry 2 – 2027-01-01 – Requirements plan reviewed and written
**Note:** Story IDs in this entry are from before the Jira renumbering; add 2 to get the current ID (for example, CB-4 is now CB-6).

**Tool:** Claude Code (opus 5.6), plan mode
**Result:** A plan with a critique of my stories, criteria for every story, priorities, non-functional requirements and assumptions.
**What it caught that I missed:**
- CB-2 only let patients log in, but staff need to log in too.
- Checking for a free slot and then saving isn't enough: two simultaneous requests could both pass. The database must enforce "one booked appointment per doctor and time" and "one per patient and time", ignoring cancelled ones.
- Undefined terms ("upcoming", "past") and no limit on how far ahead patients could book (now 30 days).
- Ownership must be checked first when cancelling, so errors never reveal other patients' appointments.
**What I changed:** chose bcrypt (it offered bcrypt or Argon2); agreed to move CB-10 to Could; added login rate limiting as a possible future story; edited the HTTPS line myself after reading the file.
**Final decision:** Approved. Written to docs/REQUIREMENTS_AND_DESIGN.md.

## Entry 3 – 2027-01-01 – Design: screens and wireframes
**Tools:** Claude (chat); Claude Code (Opus 5.6), normal mode
**What I did:** Wrote a spec for 10 screens. Review showed it had drifted from my requirements (wrong story IDs, a phone field, past appointments, out-of-scope doctor fields). I fixed these and cut it to 8 screens.
**AI output:** Claude (chat) generated wireframes from my spec. Claude Code then compared them with my text and found 5 mismatches (labels, error placement, missing buttons and message area).
**What I changed:** Fixed 3 in the wireframes and 2 in my spec.

## Entry 4 – 2027-01-01 – Data model
**Tools:** Claude (chat); Claude Code (Opus 5.6), plan mode
**What I did:** Designed the 4 tables. Review corrected "encrypted" to "hashed", added status and timestamps to appointments, and the partial unique indexes for double booking.
**What Claude Code caught:** my prompt's "no column without a requirement" rule flagged my own timestamps (I kept them and added a traceability requirement); start times not forced onto :00/:30; case-sensitive email uniqueness; the need to lock rows for status changes; the Python vs PostgreSQL weekday numbering difference.

## Entry 5 – 2027-01-01 – Architecture and API
**Tools:** Claude (chat); Claude Code (Opus 5.6), plan mode
**What I did:** Described the architecture (React/Vercel, FastAPI/Render, PostgreSQL, JWT + bcrypt). Review corrected my explanation of bcrypt vs JWT and that not all routes are protected.
**What Claude Code caught:** where the token is stored (chose sessionStorage, D10); bcrypt's 72-byte password limit; servers running in UTC; the seeded staff password leaking into Git; Render's free-tier limits.
**Result:** 15 endpoints, each traced to a story; a request-flow walkthrough; a consistent error format.

## Entry 6 – 2027-01-01 – Claude Code setup
**Tools:** Claude (chat); Claude Code (Opus 5.6)
**What I set up:** CLAUDE.md written by hand (no code yet for /init), importing only PLAN.md to save context; path-scoped rules for API, database, tests and frontend; permissions in settings.json (allow tests, ask before commits, pushes and migrations, deny .env access); three subagents: code-reviewer and security-reviewer (Opus, read-only) and test-writer (Sonnet, tests only).
**What the security-reviewer found in my permissions:** `git diff --no-index` could print .env; only `cat` was blocked; PowerShell commands weren't covered; other .env files and force-push variants slipped through.
**What I changed:** Had Claude Code fix these (checking the docs for PowerShell syntax), ignore all .env files except .env.example, and add ask rules for rm, git clean and git reset --hard.
**Tested:** Reading .env was blocked, reading .env.example worked, Get-Content .env in PowerShell was blocked, and git status ignored .env but showed .env.example.
**Takeaway:** A deny list only prevents accidents. Real protection is layered: rules, .gitignore, hooks and dev-only secrets.

## Entry 7 – 2027-01-02 – Skills and hooks
**Tools:** Claude (chat); Claude Code (Opus 5.6)
**What I set up:** Three slash-only skills: /story (runs one story through plan → approval → code → test-writer → reviewers → suggested commit, never commits), /review (combines both reviewers' findings) and /log (drafts a log entry; I edit and add it). Two hooks: a PreToolUse guard that blocks any tool call touching a .env file, in Bash and PowerShell, and a PostToolUse ruff formatter for Python files.
**What was wrong / changed:** VS Code flagged the AI-written argument-hint as invalid YAML (square brackets are read as a list); quoting it fixed it. The hook closes the gaps the security-reviewer found in my permission rules.
**Tested:** A Python one-liner reading .env, which my permission rules didn't cover, was blocked by the hook; .env.example was still readable.
**Takeaway:** Skills make the workflow repeatable; hooks enforce rules with code instead of relying on instructions.

## Entry 8 – 2027-01-02 – Phase 1: Foundation and /init comparison
**Tools:** Claude Code (Opus 5.6), plan mode
**What I did:** Planned the foundation in plan mode (structure matching my rule paths, the full migration, seed, test setup, frontend health page), approved it, then ran and verified every step myself.
**What the AI changed / I checked:** Switched to Python 3.13 and Node 22 to match what I had installed. Replaced httpx with httpx2; the name looked like a possible typosquat, so I checked PyPI: it's official, from the same maintainers. It couldn't test the database because Docker wasn't running, and my hook stopped it touching .env, so I created the .env files and ran the database steps myself.
**Tested:** migration with both partial unique indexes and the :00/:30 check, seed run twice with no duplicates, all tests passing, frontend showing "API is reachable", and "not reachable" after stopping the API.
**/init:** Ran it in plan mode so it couldn't overwrite my file. It found code conventions mine lacked (call the clock through its module, use AppError, the test fixture can't test simultaneous bookings); mine had the workflow, guardrails and domain rules it lacked. Put the conventions into backend/ and frontend/ CLAUDE.md files so they load only where needed.
**Takeaway:** /init describes the code; my CLAUDE.md describes how to work. My guardrails worked: the AI couldn't touch secrets, so that step stayed mine.

## Entry 9 – 2027-01-02 – CB-3 Create an account
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer subagents
**What happened:** Plan covered all four criteria; AC-4 is handled by design (the request schema has no role field). Duplicate emails, including simultaneous ones, are handled by the database's unique index rather than a check-then-insert.
**What the reviews caught:** each duplicate registration wrote the patient's email into the PostgreSQL log; invalid Unicode caused a 500; mismatched passwords hid other field errors. All fixed and re-tested, then re-reviewed.
**Left open:** the browser shows server errors as "couldn't reach the clinic" (missing CORS headers on 500s), to fix in the review phase.
**Tested:** 61 backend tests (27 new), lint and build clean; I tried the page myself.
**Takeaway:** The security reviewer found a privacy leak in the database log that my tests would never have caught.

## Entry 10 – 2027-01-02 – CB-4 Log in
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer
**What happened:** Login with a 60-minute HS256 JWT holding only the user id and expiry; the role is read from the database on each request; reusable get_current_user and require_role checks. Tests include forged, unsigned (alg: none), expired (59 minutes accepted, 60 refused) and deleted-user tokens.
**What the reviews caught:** the example JWT secret in .env.example was long enough to be accepted, so anyone copying it could forge logins; it's now deliberately too short. Also a 500 on oddly formed tokens, now a 401.
**What I changed:** generated my own secret and kept it out of chat and Git; noticed that fixes made after the reviews were never re-reviewed, and updated my /story skill to re-review them.
**Takeaway:** The page guard is only convenience; the API checks are the real protection.

## Entry 11 – 2027-01-02 – CB-5 See doctors
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer
**What happened:** First protected endpoint (GET /doctors) and the first page that loads data. A shared request helper sends the token, and a 401 ends the session. A late 401 for an old token can't end a newer login.
**What the reviews caught:** the security review noted that a page left open stays visible after the 60 minutes are up, until the user clicks something. That's harmless here, but it matters for pages that show patient details.
**What I decided:** left out the Book button (it comes with CB-6) and the optional filter; noted the idle-page fix for CB-7 and CB-10.
**Takeaway:** Build shared pieces once, in the first story that needs them.

## Entry 12 – 2027-01-02 – CB-6 Book an appointment
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer
**What happened:** Free-slots and booking endpoints, plus the booking page. One function computes slots for both endpoints. The database's unique indexes decide clashes (ON CONFLICT DO NOTHING), tested with two real connections booking at once: exactly one succeeds.
**What went wrong:** a test showed that FastAPI reads the body before the login check, so broken JSON from a logged-out user gets 422, not 401. Claude Code asked me instead of changing the test. Also, typing a date gave the year 0027: the browser check missed it, and the code review caught it.
**What I decided:** accepted the 422 and recorded it as D11, with the requirements updated; had D8 reworded to match the code.
**Takeaway:** Tests and reviews catch different bugs, so use both. And a test never changes without a recorded decision.

## Entry 13 – 2027-01-02 – CB-7 See upcoming appointments
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer
**What happened:** Upcoming-appointments endpoint and page. The patient comes only from the token; appointments and doctors load in one query (no N+1). Open pages now log out by themselves when the 60 minutes are up.
**What the reviews caught:** a duplicated tab keeps showing appointments after logging out in the other tab; browsers could keep a stored copy of the list (fixed with no-store headers).
**What I decided:** moved the duplicated-tab fix to Phase 8, since logout doesn't revoke the token on the server anyway (D6 trade-off).
**Takeaway:** Know where your design's protection really ends.

## Entry 14 – 2027-01-02 – CB-8 Cancel an appointment
**Tools:** Claude Code (Opus 5.6), plan mode + /story; test-writer, code-reviewer, security-reviewer
**What I did:** Approved the plan after asking Claude Code to run the browser checks itself in headless Edge, then tried the page by hand before the commit.
**What the AI produced:** Cancel endpoint that locks the appointment row before checking it (D9), a confirmation dialog, and 37 new tests (235 in total). With the lock temporarily disabled, both simultaneous-request tests failed, so they really test it.
**What was wrong / changed:** The Edge run found keyboard focus was lost after the dialog closed, which the backend tests can't see. The code review found that holding Enter on "Cancel" could also confirm it, so the dialog now starts on "Keep it". The security review found no test that another patient's appointment is never locked (a delay would reveal it exists), so one was added.
**Left open:** "Cancelling…" isn't announced to screen readers; the simultaneous-request tests can leave rows behind if their set-up fails.
**Takeaway:** Backend tests can all pass while the page still has bugs, so check it in a real browser too.
