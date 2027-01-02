from collections.abc import Sequence
from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager, joinedload

from app import booking, clock
from app.db import get_db
from app.dependencies import require_role
from app.models import Appointment, AppointmentStatus, Doctor, User, UserRole
from app.schemas.appointment import (
    AppointmentId,
    AppointmentResponse,
    BookingRequest,
    DayAppointment,
    UpcomingAppointment,
)

router = APIRouter(prefix="/appointments", tags=["appointments"])

# The limits keep the end of the day within the dates Python can handle.
ScheduleDate = Annotated[date, Query(ge=date(2000, 1, 1), le=date(2100, 12, 31))]


@router.post("", status_code=201, response_model=AppointmentResponse)
def book_appointment(
    details: BookingRequest,
    patient: Annotated[User, Depends(require_role(UserRole.PATIENT))],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Book a slot for the logged-in patient."""
    appointment = booking.book(db, patient, details.doctor_id, details.start_time)
    db.commit()
    return appointment


@router.get(
    "",
    response_model=list[DayAppointment],
    dependencies=[Depends(require_role(UserRole.STAFF))],
)
def list_day_appointments(
    db: Annotated[Session, Depends(get_db)], date: ScheduleDate | None = None
) -> Sequence[Appointment]:
    """Every appointment on a day, whatever its status. Today if no date is given."""
    day_start = datetime.combine(date or clock.today(), time.min, clock.CLINIC_TZ)
    return db.scalars(
        select(Appointment)
        .join(Appointment.doctor)
        .where(
            Appointment.start_time >= day_start,
            Appointment.start_time < day_start + timedelta(days=1),
        )
        .options(
            contains_eager(Appointment.doctor),
            # Leaves out the password hash.
            joinedload(Appointment.patient).load_only(User.name, User.email),
        )
        .order_by(Appointment.start_time, Doctor.name, Appointment.id)
    ).all()


@router.get("/mine", response_model=list[UpcomingAppointment])
def list_my_appointments(
    patient: Annotated[User, Depends(require_role(UserRole.PATIENT))],
    db: Annotated[Session, Depends(get_db)],
) -> Sequence[Appointment]:
    """The logged-in patient's upcoming appointments, soonest first."""
    return db.scalars(
        select(Appointment)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status == AppointmentStatus.BOOKED,
            Appointment.start_time > clock.now(),
        )
        .options(joinedload(Appointment.doctor))
        .order_by(Appointment.start_time)
    ).all()


@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
def cancel_appointment(
    appointment_id: AppointmentId,
    patient: Annotated[User, Depends(require_role(UserRole.PATIENT))],
    db: Annotated[Session, Depends(get_db)],
) -> Appointment:
    """Cancel one of the logged-in patient's upcoming appointments."""
    appointment = booking.cancel(db, patient, appointment_id)
    db.commit()
    return appointment
