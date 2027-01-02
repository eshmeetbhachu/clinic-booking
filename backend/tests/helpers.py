"""Values and set-up steps shared by several test files."""

from datetime import date, datetime, time

from app import clock
from app.models import (
    Appointment,
    AppointmentStatus,
    Doctor,
    User,
    UserRole,
    WorkingHours,
)
from app.security import create_token

NOW = datetime(2030, 3, 15, 10, 0, tzinfo=clock.CLINIC_TZ)  # a Friday
TODAY = NOW.date()
MONDAY = date(2030, 3, 18)
DAY_30 = date(2030, 4, 14)  # a Sunday
DAY_31 = date(2030, 4, 15)
EVERY_DAY = range(7)

NOT_LOGGED_IN = {"code": "not_logged_in", "message": "Please log in to continue."}
FORBIDDEN = {
    "code": "forbidden",
    "message": "You don't have permission to do this.",
}


def at(day: date, hour: int, minute: int = 0) -> datetime:
    """A moment in clinic time."""
    return datetime.combine(day, time(hour, minute), clock.CLINIC_TZ)


def create_user(
    db,
    email,
    role=UserRole.PATIENT,
    # Most tests never log in, so the hash doesn't need to be a real one.
    password_hash="not-a-real-hash",
):
    user = User(name="Test User", email=email, password_hash=password_hash, role=role)
    db.add(user)
    db.commit()
    return user


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def headers_of(user):
    return bearer(create_token(user.id))


def headers_for(db, role):
    """Headers for a new user with this role."""
    return headers_of(create_user(db, f"{role.value}@example.com", role))


def add_doctor(db, start=time(9), end=time(11), days=EVERY_DAY, name="Dr. Mehta"):
    """A doctor who works these hours on these weekdays (0 = Monday)."""
    doctor = Doctor(name=name, specialisation="Dermatology")
    db.add(doctor)
    db.flush()
    db.add_all(
        WorkingHours(doctor_id=doctor.id, day_of_week=d, start_time=start, end_time=end)
        for d in days
    )
    db.commit()
    return doctor


def add_appointment(db, patient, doctor, start, status=AppointmentStatus.BOOKED):
    appointment = Appointment(
        patient_id=patient.id, doctor_id=doctor.id, start_time=start, status=status
    )
    db.add(appointment)
    db.commit()
    return appointment
