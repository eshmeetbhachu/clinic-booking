"""The booking rules: which slots exist, which are free and which can be booked."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import clock
from app.errors import AppError
from app.models import Appointment, AppointmentStatus, Doctor, User, WorkingHours

SLOT_LENGTH = timedelta(minutes=30)
MAX_DAYS_AHEAD = 30


def past_error() -> AppError:
    return AppError(
        422,
        "past_time",
        "Past appointments cannot be booked. Please choose a later time.",
    )


def too_far_ahead_error() -> AppError:
    return AppError(
        422,
        "too_far_ahead",
        f"Appointments can be booked up to {MAX_DAYS_AHEAD} days ahead. "
        "Please choose an earlier date.",
    )


def check_doctor_exists(db: Session, doctor_id: int) -> None:
    if db.get(Doctor, doctor_id) is None:
        raise AppError(404, "doctor_not_found", "We couldn't find this doctor.")


def slots_on(db: Session, doctor_id: int, day: date) -> list[datetime]:
    """Every slot in the doctor's working hours on this date, free or not."""
    hours = db.scalar(
        select(WorkingHours).where(
            WorkingHours.doctor_id == doctor_id,
            WorkingHours.day_of_week == day.weekday(),
        )
    )
    if hours is None:
        return []  # a day off (D7)

    slots = []
    start = datetime.combine(day, hours.start_time, clock.CLINIC_TZ)
    closing = datetime.combine(day, hours.end_time, clock.CLINIC_TZ)
    while start + SLOT_LENGTH <= closing:
        slots.append(start)
        start += SLOT_LENGTH
    return slots


def free_slots_on(db: Session, doctor_id: int, day: date) -> list[datetime]:
    """The slots on this date that are still to come and not booked."""
    check_doctor_exists(db, doctor_id)
    if day < clock.today():
        raise past_error()
    if day > clock.today() + timedelta(days=MAX_DAYS_AHEAD):
        raise too_far_ahead_error()

    slots = slots_on(db, doctor_id, day)
    booked = set(
        db.scalars(
            select(Appointment.start_time).where(
                Appointment.doctor_id == doctor_id,
                Appointment.start_time.in_(slots),
                Appointment.status == AppointmentStatus.BOOKED,
            )
        )
    )
    now = clock.now()
    return [slot for slot in slots if slot > now and slot not in booked]


def check_bookable(db: Session, doctor_id: int, start: datetime) -> None:
    """Check the time itself, in the order the design gives. Not who has booked it."""
    if start <= clock.now():
        raise past_error()
    first_day_too_far = clock.today() + timedelta(days=MAX_DAYS_AHEAD + 1)
    if start >= datetime.combine(first_day_too_far, time.min, clock.CLINIC_TZ):
        raise too_far_ahead_error()
    if start not in slots_on(db, doctor_id, start.astimezone(clock.CLINIC_TZ).date()):
        raise AppError(
            422,
            "doctor_unavailable",
            "The doctor is not available at this time. Please choose another slot.",
        )


def book(db: Session, patient: User, doctor_id: int, start: datetime) -> Appointment:
    """Book a slot for the patient, or raise an error saying why it can't be booked."""
    check_doctor_exists(db, doctor_id)
    check_bookable(db, doctor_id, start)

    # The two unique indexes decide, so simultaneous requests are covered too (D8).
    # DO NOTHING avoids a database error, which PostgreSQL would log.
    appointment = db.scalar(
        insert(Appointment)
        .values(patient_id=patient.id, doctor_id=doctor_id, start_time=start)
        .on_conflict_do_nothing()
        .returning(Appointment)
    )
    if appointment is not None:
        return appointment

    own_booking = db.scalar(
        select(Appointment.id).where(
            Appointment.patient_id == patient.id,
            Appointment.start_time == start,
            Appointment.status == AppointmentStatus.BOOKED,
        )
    )
    if own_booking is not None:
        raise AppError(
            409,
            "overlapping_appointment",
            "You already have an appointment at this time.",
        )
    raise AppError(
        409,
        "slot_taken",
        "This slot is no longer available. Please choose another one.",
    )
