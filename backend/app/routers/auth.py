from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import AppError
from app.models import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
)
from app.security import create_token, hash_password, verify_password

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


@router.post("/login")
def login(
    details: LoginRequest, db: Annotated[Session, Depends(get_db)]
) -> LoginResponse:
    """Log in a patient or staff member."""
    user = db.scalar(
        select(User).where(func.lower(User.email) == func.lower(details.email))
    )
    if user is None or not verify_password(
        details.password.get_secret_value(), user.password_hash
    ):
        # The same answer in both cases, so it doesn't say which one was wrong.
        raise AppError(401, "invalid_login", "Invalid email or password.")
    return LoginResponse(token=create_token(user.id), role=user.role)
