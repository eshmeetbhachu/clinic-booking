from datetime import time

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class WorkingHours(Base):
    """One time range for a doctor on a weekday. No row means a day off (D7)."""

    __tablename__ = "working_hours"
    __table_args__ = (
        UniqueConstraint(
            "doctor_id", "day_of_week", name="uq_working_hours_doctor_day"
        ),
        CheckConstraint(
            "day_of_week BETWEEN 0 AND 6", name="ck_working_hours_day_of_week"
        ),
        CheckConstraint(
            "mod(extract(epoch FROM start_time), 1800) = 0",
            name="ck_working_hours_start_on_half_hour",
        ),
        CheckConstraint(
            "mod(extract(epoch FROM end_time), 1800) = 0",
            name="ck_working_hours_end_on_half_hour",
        ),
        CheckConstraint(
            "end_time > start_time", name="ck_working_hours_end_after_start"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    # 0 is Monday and 6 is Sunday, the same as Python's date.weekday().
    day_of_week: Mapped[int]
    start_time: Mapped[time]
    end_time: Mapped[time]
