from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user
from app.models import Doctor
from app.schemas.doctor import DoctorResponse

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get(
    "", response_model=list[DoctorResponse], dependencies=[Depends(get_current_user)]
)
def list_doctors(db: Annotated[Session, Depends(get_db)]) -> Sequence[Doctor]:
    """Every doctor, by name. For patients and staff."""
    return db.scalars(select(Doctor).order_by(Doctor.name, Doctor.id)).all()
