"""Login and role checks for protected endpoints."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import AppError
from app.models import User, UserRole
from app.security import read_token

# auto_error is off so that a missing token gets our own error format.
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
    response: Response,
) -> User:
    """The logged-in user, loaded from the database on every request."""
    user_id = read_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise AppError(401, "not_logged_in", "Please log in to continue.")
    # Browsers must not keep one user's data where the next user could see it.
    response.headers["Cache-Control"] = "no-store"
    return user


def require_role(role: UserRole) -> Callable[[User], User]:
    """A dependency that returns the logged-in user only if they have this role."""

    def check_role(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role is not role:
            raise AppError(403, "forbidden", "You don't have permission to do this.")
        return user

    return check_role
