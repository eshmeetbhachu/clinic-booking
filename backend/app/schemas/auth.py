from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from pydantic import AfterValidator, BaseModel, SecretStr, field_validator

from app.models import UserRole


def can_be_stored(text: str) -> bool:
    """False for the few characters that UTF-8 or PostgreSQL can't hold."""
    try:
        text.encode()
    except UnicodeEncodeError:
        return False
    return "\x00" not in text


def normalise_email(email: str) -> str:
    """Normalised, so one address typed in two Unicode forms is one account."""
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError:
        raise ValueError(
            "Enter a valid email address, like asha@example.com."
        ) from None


# Registration and login must normalise emails in the same way.
Email = Annotated[str, AfterValidator(normalise_email)]


class RegisterRequest(BaseModel):
    """A new patient. Has no role, so one sent by the browser is ignored."""

    name: str
    email: Email
    # SecretStr keeps the password out of logs and error messages.
    password: SecretStr

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("Enter your full name.")
        if not can_be_stored(name):
            raise ValueError("Your name contains a character that is not allowed.")
        return name

    @field_validator("password")
    @classmethod
    def check_password(cls, password: SecretStr) -> SecretStr:
        value = password.get_secret_value()
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters.")
        if not can_be_stored(value):
            raise ValueError("Password contains a character that is not allowed.")
        # bcrypt's limit is in bytes, and some characters take more than one.
        if len(value.encode()) > 72:
            raise ValueError("Password is too long. Please use a shorter one.")
        return password


class RegisterResponse(BaseModel):
    id: int
    name: str
    email: str


class LoginRequest(BaseModel):
    email: Email
    password: SecretStr

    @field_validator("password")
    @classmethod
    def check_password(cls, password: SecretStr) -> SecretStr:
        # The registration rules don't apply: a wrong password is just wrong.
        if not password.get_secret_value():
            raise ValueError("Enter your password.")
        return password


class LoginResponse(BaseModel):
    token: str
    role: UserRole
