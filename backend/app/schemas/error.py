from pydantic import BaseModel


class ErrorResponse(BaseModel):
    code: str
    message: str
    # Present only for invalid input: field name to message.
    fields: dict[str, str] | None = None
