"""AutoPulse FastAPI v1 entrypoint (intentionally synchronous baseline)."""

import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.api.events import router as events_router
from app.api.health import router as health_router
from app.api.jobs import router as jobs_router
from app.api.rules import router as rules_router
from app.config import get_settings
from app.core.logging import configure_logging, request_id_ctx
from app.database import Base, engine
from app.models import webhook as _models  # noqa: F401  # Register ORM models on Base.metadata

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema on startup and dispose pools on SIGTERM/shutdown."""
    logger.info(
        "Starting AutoPulse API",
        extra={"service": settings.app_name, "environment": settings.app_env},
    )
    if settings.auto_create_tables:
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("Database schema verified via auto_create_tables")
        except SQLAlchemyError as exc:
            logger.exception("Failed to initialize database on startup", extra={"error": str(exc)})
            raise
    else:
        logger.info("Skipping auto_create_tables (schema managed by Alembic)")

    yield

    logger.info("Shutting down AutoPulse API gracefully; disposing database connections")
    engine.dispose()


app = FastAPI(
    title="AutoPulse API (v1 Synchronous Baseline)",
    version="0.1.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_context_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Propagate X-Request-ID and emit structured access logs."""
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_ctx.set(req_id)
    started = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.exception(
            "Unhandled error processing request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "duration_ms": duration_ms,
            },
        )
        request_id_ctx.reset(token)
        raise

    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = req_id
    logger.info(
        "HTTP request completed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    request_id_ctx.reset(token)
    return response


app.include_router(health_router)
app.include_router(rules_router)
app.include_router(events_router)
app.include_router(jobs_router)
