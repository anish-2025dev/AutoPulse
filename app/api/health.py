"""Liveness, readiness, and summary health endpoints."""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import check_db_connection
from app.schemas.webhook import HealthResponse, LivenessResponse

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=LivenessResponse)
def liveness() -> LivenessResponse:
    """Process-level liveness probe (does not check external dependencies)."""
    settings = get_settings()
    return LivenessResponse(status="alive", service=settings.app_name)


def _dependency_health_response() -> JSONResponse:
    settings = get_settings()
    db_ok, db_error = check_db_connection()

    payload = HealthResponse(
        status="healthy" if db_ok else "unhealthy",
        service=settings.app_name,
        environment=settings.app_env,
        checks={"database": "up" if db_ok else "down"},
        detail=None if db_ok else f"PostgreSQL unreachable: {db_error}",
    )
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload.model_dump())


@router.get("/health/ready", response_model=HealthResponse)
def readiness() -> JSONResponse:
    """Dependency-level readiness probe (verifies PostgreSQL connectivity)."""
    return _dependency_health_response()


@router.get("/health", response_model=HealthResponse)
def health_summary() -> JSONResponse:
    """Compatibility summary health endpoint reporting service and DB status."""
    return _dependency_health_response()
