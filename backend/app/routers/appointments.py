from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import booking, clock
from app.db import get_db
from app.dependencies import require_role
from app.models import Appointment, AppointmentStatus, User, UserRole
from app.schemas.appointment import (
    AppointmentId,
    AppointmentResponse,
    BookingRequest,
    UpcomingAppointment,
)

router = APIRouter(prefix="/appointments", tags=["appointments"])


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
