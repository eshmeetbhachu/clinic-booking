from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.routers import appointments, auth, doctors
from app.schemas.health import HealthResponse

app = FastAPI(title="Clinic Booking API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().frontend_origin],
    allow_methods=["GET", "POST", "PUT", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)
register_error_handlers(app)
app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(appointments.router)


@app.get("/health")
def health() -> HealthResponse:
    """Say that the API is running. Does not check the database."""
    return HealthResponse()
