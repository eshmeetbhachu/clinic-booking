from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import booking
from app.db import get_db
from app.dependencies import require_role
from app.models import Appointment, User, UserRole
from app.schemas.appointment import AppointmentResponse, BookingRequest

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
