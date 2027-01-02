from datetime import datetime
from enum import Enum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, pg_enum
from app.models.doctor import Doctor
from app.models.user import User


class AppointmentStatus(Enum):
    BOOKED = "booked"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        # These two indexes prevent double booking, even for simultaneous
        # requests (D8). They cover booked rows only, so cancelling frees a slot.
        Index(
            "uq_appointments_doctor_start_booked",
            "doctor_id",
            "start_time",
            unique=True,
            postgresql_where=text("status = 'booked'"),
        ),
        Index(
            "uq_appointments_patient_start_booked",
            "patient_id",
            "start_time",
            unique=True,
            postgresql_where=text("status = 'booked'"),
        ),
        # Counts seconds since 1970 in UTC, so the session's timezone doesn't
        # matter. India is 5h30 from UTC, so its half hours are UTC half hours.
        CheckConstraint(
            "mod(extract(epoch FROM start_time), 1800) = 0",
            name="ck_appointments_start_on_half_hour",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[AppointmentStatus] = mapped_column(
        pg_enum(AppointmentStatus, "appointment_status"),
        server_default=AppointmentStatus.BOOKED.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    doctor: Mapped[Doctor] = relationship()
    patient: Mapped[User] = relationship()
