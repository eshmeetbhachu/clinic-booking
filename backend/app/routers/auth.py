from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import AppError
from app.models import User, UserRole
from app.schemas.auth import RegisterRequest, RegisterResponse
from app.security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(
    details: RegisterRequest, db: Annotated[Session, Depends(get_db)]
) -> RegisterResponse:
    """Create a patient account. Staff accounts are only ever seeded (D1)."""
    # The unique index decides, so simultaneous requests are covered too. DO NOTHING
    # avoids a database error, which PostgreSQL would log with the patient's email.
    user_id = db.scalar(
        insert(User)
        .values(
            name=details.name,
            email=details.email,
            password_hash=hash_password(details.password.get_secret_value()),
            role=UserRole.PATIENT,
        )
        .on_conflict_do_nothing(index_elements=[func.lower(User.email)])
        .returning(User.id)
    )
    if user_id is None:
        raise AppError(409, "email_taken", "This email is already registered.")
    db.commit()
    return RegisterResponse(id=user_id, name=details.name, email=details.email)
