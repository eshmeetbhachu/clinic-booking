"""Password hashing and login tokens."""

from datetime import timedelta

import bcrypt
import jwt

from app import clock
from app.config import get_settings

TOKEN_LIFETIME = timedelta(minutes=60)
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """A salted bcrypt hash (D6). Raises ValueError over 72 bytes, bcrypt's limit."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        # Over 72 bytes or not valid Unicode, so it can't be anyone's password.
        return False


def create_token(user_id: int) -> str:
    """A signed token holding only the user's id and when it expires."""
    expires_at = clock.now() + TOKEN_LIFETIME
    return jwt.encode(
        {"sub": str(user_id), "exp": int(expires_at.timestamp())},
        get_settings().jwt_secret.get_secret_value(),
        algorithm=ALGORITHM,
    )


def read_token(token: str) -> int | None:
    """The user's id, or None if the token is invalid or has expired."""
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            # Expiry is checked below, because PyJWT can't use the clinic clock.
            options={"require": ["sub", "exp"], "verify_exp": False},
        )
        user_id, expires_at = int(claims["sub"]), int(claims["exp"])
    except (jwt.InvalidTokenError, TypeError, ValueError):
        return None
    return user_id if clock.now().timestamp() < expires_at else None
