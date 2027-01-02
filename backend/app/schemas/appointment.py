from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_serializer

from app.clock import CLINIC_TZ
from app.schemas.doctor import DoctorId


class BookingRequest(BaseModel):
    """Has no patient: that comes from the token."""

    doctor_id: DoctorId
    start_time: AwareDatetime


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: int
    start_time: datetime

    @field_serializer("start_time")
    def in_clinic_time(self, start_time: datetime) -> str:
        return start_time.astimezone(CLINIC_TZ).isoformat()
