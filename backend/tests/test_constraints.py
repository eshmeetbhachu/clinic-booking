"""The rules that the database itself enforces (Constraints in the design doc)."""

from contextlib import contextmanager
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.clock import CLINIC_TZ
from app.models import (
    Appointment,
    AppointmentStatus,
    Doctor,
    User,
    UserRole,
    WorkingHours,
)

SLOT = datetime(2027, 1, 4, 10, 0, tzinfo=CLINIC_TZ)


@contextmanager
def rejected_by(constraint: str):
    """Check that the database refuses the change because of this constraint."""
    with pytest.raises(IntegrityError) as error:
        yield
    assert error.value.orig.diag.constraint_name == constraint


def add(db, *rows):
    db.add_all(rows)
    db.flush()


def new_user(email):
    return User(name="Test Patient", email=email, password_hash="not-a-real-hash")


@pytest.fixture
def patients(db):
    rows = [new_user("one@example.com"), new_user("two@example.com")]
    add(db, *rows)
    return rows


@pytest.fixture
def doctors(db):
    rows = [Doctor(name=f"Dr. {n}", specialisation="Testing") for n in ("A", "B")]
    add(db, *rows)
    return rows


def appointment(patient, doctor, start=SLOT, **values):
    return Appointment(
        patient_id=patient.id, doctor_id=doctor.id, start_time=start, **values
    )


def hours(doctor, day=0, start=time(9), end=time(17)):
    return WorkingHours(
        doctor_id=doctor.id, day_of_week=day, start_time=start, end_time=end
    )


def test_defaults(db, patients, doctors):
    booking = appointment(patients[0], doctors[0])
    add(db, booking)

    assert patients[0].role is UserRole.PATIENT
    assert booking.status is AppointmentStatus.BOOKED
    assert patients[0].created_at and booking.created_at and booking.updated_at


def test_email_is_unique_ignoring_case(db, patients):
    with rejected_by("uq_users_email_lower"):
        add(db, new_user("ONE@example.com"))


def test_doctor_cannot_be_booked_twice_at_one_time(db, patients, doctors):
    add(db, appointment(patients[0], doctors[0]))

    with rejected_by("uq_appointments_doctor_start_booked"):
        add(db, appointment(patients[1], doctors[0]))


def test_patient_cannot_be_booked_twice_at_one_time(db, patients, doctors):
    add(db, appointment(patients[0], doctors[0]))

    with rejected_by("uq_appointments_patient_start_booked"):
        add(db, appointment(patients[0], doctors[1]))


def test_cancelled_slot_can_be_booked_again(db, patients, doctors):
    first = appointment(patients[0], doctors[0])
    add(db, first)
    first.status = AppointmentStatus.CANCELLED
    db.flush()

    add(db, appointment(patients[1], doctors[0]), appointment(patients[0], doctors[1]))


def test_appointment_can_start_on_the_half_hour(db, patients, doctors):
    add(db, appointment(patients[0], doctors[0], SLOT + timedelta(minutes=30)))


@pytest.mark.parametrize(
    "offset", [timedelta(minutes=7), timedelta(minutes=15), timedelta(seconds=1)]
)
def test_appointment_must_start_on_00_or_30(db, patients, doctors, offset):
    with rejected_by("ck_appointments_start_on_half_hour"):
        add(db, appointment(patients[0], doctors[0], SLOT + offset))


def test_one_working_hours_row_per_doctor_and_weekday(db, doctors):
    add(db, hours(doctors[0], day=0), hours(doctors[0], day=6), hours(doctors[1]))

    with rejected_by("uq_working_hours_doctor_day"):
        add(db, hours(doctors[0], day=0))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"day": -1}, "ck_working_hours_day_of_week"),
        ({"day": 7}, "ck_working_hours_day_of_week"),
        ({"start": time(9, 10)}, "ck_working_hours_start_on_half_hour"),
        ({"end": time(17, 10)}, "ck_working_hours_end_on_half_hour"),
        ({"end": time(9)}, "ck_working_hours_end_after_start"),
        ({"end": time(8)}, "ck_working_hours_end_after_start"),
    ],
)
def test_invalid_working_hours_are_rejected(db, doctors, values, constraint):
    with rejected_by(constraint):
        add(db, hours(doctors[0], **values))


@pytest.mark.parametrize("column", ["patient_id", "doctor_id"])
def test_appointment_needs_an_existing_patient_and_doctor(
    db, patients, doctors, column
):
    booking = appointment(patients[0], doctors[0])
    setattr(booking, column, 0)

    with rejected_by(f"appointments_{column}_fkey"):
        add(db, booking)


def test_working_hours_need_an_existing_doctor(db):
    row = WorkingHours(
        doctor_id=0, day_of_week=0, start_time=time(9), end_time=time(17)
    )

    with rejected_by("working_hours_doctor_id_fkey"):
        add(db, row)
