"""Clinic time. The only place the application reads the current time.

Call it through the module (`from app import clock`, then `clock.now()`), so a
test can replace `clock.now` and control both functions.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

CLINIC_TZ = ZoneInfo("Asia/Kolkata")


def now() -> datetime:
    """The current time in the clinic, with its timezone."""
    return datetime.now(CLINIC_TZ)


def today() -> date:
    """Today's date in the clinic, whatever the server's timezone."""
    return now().astimezone(CLINIC_TZ).date()
