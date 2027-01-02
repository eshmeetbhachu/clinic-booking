"""All models. Importing this package registers every table on Base.metadata."""

from app.models.appointment import Appointment, AppointmentStatus
from app.models.base import Base
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.models.working_hours import WorkingHours

__all__ = [
    "Appointment",
    "AppointmentStatus",
    "Base",
    "Doctor",
    "User",
    "UserRole",
    "WorkingHours",
]
