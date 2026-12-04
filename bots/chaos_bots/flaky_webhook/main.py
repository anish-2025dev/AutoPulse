"""Mock Flaky Webhook Target for simulating downstream failures and delays."""

import asyncio
import json
import logging
import os
import sys
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

logging.basicConfig(
    stream=sys.stdout,
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}',
)
logger = logging.getLogger("mock-webhook")

FailureMode = Literal["ok", "error_500", "rate_limit", "timeout", "drop"]


class MockConfig(BaseModel):
    """Runtime fault-injection configuration."""

    mode: FailureMode = "ok"
    delay_ms: int = Field(default=0, ge=0, le=120000)


_DEFAULT_MODE: FailureMode = os.getenv("MOCK_WEBHOOK_DEFAULT_MODE", "ok")  # type: ignore[assignment]
_DEFAULT_DELAY_MS = int(os.getenv("MOCK_WEBHOOK_DEFAULT_DELAY_MS", "0"))
_state = MockConfig(mode=_DEFAULT_MODE, delay_ms=_DEFAULT_DELAY_MS)

app = FastAPI(title="AutoPulse Mock Flaky Webhook", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check for Docker Compose."""
    return {"status": "alive", "service": "mock-webhook"}


@app.get("/admin/config", response_model=MockConfig)
def get_config() -> MockConfig:
    """Return current fault-injection settings."""
    return _state


@app.post("/admin/config", response_model=MockConfig)
def update_config(new_config: MockConfig) -> MockConfig:
    """Dynamically change fault-injection mode and latency without restarting."""
    _state.mode = new_config.mode
    _state.delay_ms = new_config.delay_ms
    logger.info("Updated mock-webhook config: mode=%s delay_ms=%s", _state.mode, _state.delay_ms)
    return _state


@app.post("/webhook")
async def receive_webhook(
    request: Request,
    mode: FailureMode | None = Query(default=None),
    delay_ms: int | None = Query(default=None, ge=0, le=120000),
) -> Response:
    """Simulate 200 OK, 500, 429, slow responses, timeouts, or abrupt connection drops."""
    active_mode = mode or _state.mode
    active_delay_ms = delay_ms if delay_ms is not None else _state.delay_ms

    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        body = {}

    event_id = body.get("event_id", "-")
    job_id = body.get("job_id", "-")
    logger.info(
        "Received webhook event_id=%s job_id=%s mode=%s delay_ms=%s",
        event_id,
        job_id,
        active_mode,
        active_delay_ms,
    )

    if active_delay_ms > 0:
        await asyncio.sleep(active_delay_ms / 1000.0)

    if active_mode == "timeout":
        # Sleep longer than typical upstream and API HTTP client timeouts.
        await asyncio.sleep(60.0)
        return JSONResponse(status_code=200, content={"status": "late_ok", "event_id": event_id})

    if active_mode == "drop":
        # Advertise a larger body than sent and raise mid-stream so the socket closes abruptly.
        async def _abrupt_stream() -> AsyncIterator[bytes]:
            yield b'{"partial":'
            raise RuntimeError("Simulated abrupt connection drop")

        return StreamingResponse(
            _abrupt_stream(),
            status_code=200,
            headers={"Content-Length": "1024", "Content-Type": "application/json"},
        )

    if active_mode == "error_500":
        return JSONResponse(
            status_code=500,
            content={"error": "simulated_downstream_failure", "event_id": event_id},
        )

    if active_mode == "rate_limit":
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": "5"},
            content={"error": "rate_limited", "event_id": event_id},
        )

    return JSONResponse(
        status_code=200,
        content={
            "status": "received",
            "event_id": event_id,
            "job_id": job_id,
            "received_at": datetime.now(UTC).isoformat(),
            "echo": json.loads(json.dumps(body, default=str)),
        },
    )
