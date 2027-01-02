from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# The largest id the database column can hold. Anything bigger would be an error there.
DoctorId = Annotated[int, Field(ge=1, le=2_147_483_647)]


class DoctorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    specialisation: str
