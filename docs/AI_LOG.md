# AI Usage Log

## Entry 1 – 2027-01-01 – Requirements: stories and acceptance criteria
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


