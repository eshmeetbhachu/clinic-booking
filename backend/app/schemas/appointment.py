from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, PlainSerializer

from app.clock import CLINIC_TZ
from app.models import AppointmentStatus
from app.schemas.doctor import DoctorId, DoctorResponse


def in_clinic_time(moment: datetime) -> str:
    return moment.astimezone(CLINIC_TZ).isoformat()


# The database returns times in its own timezone, so convert them on the way out.
ClinicTime = Annotated[datetime, PlainSerializer(in_clinic_time)]


# The largest id the database column can hold, as for DoctorId.
AppointmentId = Annotated[int, Field(ge=1, le=2_147_483_647)]


class BookingRequest(BaseModel):
    """Has no patient: that comes from the token."""

    doctor_id: DoctorId
    start_time: AwareDatetime


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: int
    start_time: ClinicTime


class UpcomingAppointment(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: ClinicTime
    doctor: DoctorResponse


class PatientDetails(BaseModel):
    """What staff see of a patient. Nothing else may be added without a story."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    email: str


class DayAppointment(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: ClinicTime
    status: AppointmentStatus
    doctor: DoctorResponse
    patient: PatientDetails
