"""Password hashing."""

import bcrypt


def hash_password(password: str) -> str:
    """A salted bcrypt hash (D6). Raises ValueError over 72 bytes, bcrypt's limit."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
