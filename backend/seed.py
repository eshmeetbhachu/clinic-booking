"""Add the sample data: one staff account, four doctors and their weekly hours.

Run from the backend folder, after the migrations: python seed.py
Safe to run again: it never changes or duplicates data that is already there.
"""

from datetime import time

import bcrypt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import Doctor, User, UserRole, WorkingHours

STAFF_NAME = "Clinic Staff"
STAFF_EMAIL = "staff@example.com"

MON, TUE, WED, THU, FRI, SAT = range(6)

# (name, specialisation, {weekday: (start, end)}). A missing weekday is a day off.
DOCTORS = [
    (
        "Dr. Asha Mehta",
        "General Medicine",
        {day: (time(9), time(17)) for day in (MON, TUE, WED, THU, FRI)},
    ),
    (
        "Dr. Rohan Iyer",
        "Cardiology",
        {day: (time(10), time(14)) for day in (MON, WED, FRI)},
    ),
    (
        "Dr. Neha Kapoor",
        "Dermatology",
        {
            TUE: (time(11), time(18, 30)),
            THU: (time(11), time(18, 30)),
            SAT: (time(9, 30), time(13)),
        },
    ),
    (
        "Dr. Vikram Rao",
        "Paediatrics",
        {day: (time(8, 30), time(12, 30)) for day in (MON, TUE, THU, FRI, SAT)},
    ),
]


class SeedError(Exception):
    """The sample data cannot be added. The message says what to do."""


def seed_staff(session: Session, password: str) -> bool:
    """Add the staff account. Returns False if it already exists."""
    existing = session.scalar(
        select(User).where(func.lower(User.email) == STAFF_EMAIL.lower())
    )
    if existing is not None:
        if existing.role is not UserRole.STAFF:
            raise SeedError(f"{STAFF_EMAIL} already belongs to a patient account.")
        return False

    password_bytes = password.encode()
    if len(password) < 8 or len(password_bytes) > 72:
        raise SeedError("SEED_STAFF_PASSWORD must be 8 characters to 72 bytes long.")
    session.add(
        User(
            name=STAFF_NAME,
            email=STAFF_EMAIL,
            password_hash=bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode(),
            role=UserRole.STAFF,
        )
    )
    return True


def seed_doctors(session: Session) -> bool:
    """Add the doctors and their hours. Returns False if there are any doctors.

    Looking for any doctor, not for these names, means that running this again
    can't bring back a doctor that staff renamed or reset hours they changed.
    """
    if session.scalar(select(Doctor.id).limit(1)) is not None:
        return False

    for name, specialisation, hours in DOCTORS:
        doctor = Doctor(name=name, specialisation=specialisation)
        session.add(doctor)
        session.flush()  # gives the doctor an id
        for day, (start, end) in hours.items():
            session.add(
                WorkingHours(
                    doctor_id=doctor.id, day_of_week=day, start_time=start, end_time=end
                )
            )
    return True


def main() -> None:
    password = get_settings().seed_staff_password
    if password is None:
        raise SystemExit("Set SEED_STAFF_PASSWORD first (see .env.example).")

    try:
        # One transaction: either everything is saved or nothing is.
        with SessionLocal.begin() as session:
            staff_added = seed_staff(session, password.get_secret_value())
            doctors_added = seed_doctors(session)
    except SeedError as error:
        raise SystemExit(f"Nothing was added. {error}") from None

    print(f"Staff account: {'added' if staff_added else 'already there'}")
    print(f"Doctors: {'added' if doctors_added else 'already there'}")


if __name__ == "__main__":
    main()
