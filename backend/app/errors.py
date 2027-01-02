"""The shared error format: a code, a message and, for invalid input, a message per field."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.error import ErrorResponse

HTTP_ERRORS = {
    404: ("not_found", "We couldn't find what you were looking for."),
    405: ("method_not_allowed", "This action is not supported."),
}
DEFAULT_HTTP_ERROR = (
    "request_failed",
    "The request could not be completed. Please try again.",
)


class AppError(Exception):
    """Raise this to send the user an error with a chosen status, code and message."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def error_response(
    status_code: int,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, fields=fields)
    return JSONResponse(
        body.model_dump(exclude_none=True), status_code=status_code, headers=headers
    )


def field_messages(errors: list[dict]) -> dict[str, str]:
    """Map each invalid field to its first message. Never includes the rejected value."""
    fields: dict[str, str] = {}
    for error in errors:
        # The location starts with where the value was: body, query or path.
        source, *path = error["loc"]
        if error["type"] == "json_invalid":
            path = []
        name = ".".join(str(part) for part in path) or str(source)
        fields.setdefault(name, error["msg"].removeprefix("Value error, "))
    return fields


def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message)


def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return error_response(
        422,
        "validation_error",
        "Some details are invalid. Please check them and try again.",
        fields=field_messages(exc.errors()),
    )


def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
    code, message = HTTP_ERRORS.get(exc.status_code, DEFAULT_HTTP_ERROR)
    return error_response(exc.status_code, code, message, headers=exc.headers)


def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # The server still logs the exception; the user sees only this message.
    return error_response(
        500, "server_error", "Something went wrong on our side. Please try again later."
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
