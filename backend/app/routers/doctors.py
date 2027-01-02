from collections.abc import Sequence
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import booking
from app.db import get_db
from app.dependencies import get_current_user, require_role
from app.models import Doctor, UserRole
from app.schemas.doctor import DoctorId, DoctorResponse

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get(
    "", response_model=list[DoctorResponse], dependencies=[Depends(get_current_user)]
)
def list_doctors(db: Annotated[Session, Depends(get_db)]) -> Sequence[Doctor]:
    """Every doctor, by name. For patients and staff."""
    return db.scalars(select(Doctor).order_by(Doctor.name, Doctor.id)).all()


@router.get(
    "/{doctor_id}/slots", dependencies=[Depends(require_role(UserRole.PATIENT))]
)
def list_free_slots(
    doctor_id: DoctorId, date: date, db: Annotated[Session, Depends(get_db)]
) -> list[datetime]:
    """The start times of a doctor's free slots on a date, in clinic time."""
    return booking.free_slots_on(db, doctor_id, date)
