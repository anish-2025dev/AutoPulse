"""Mock Flaky Webhook Target for simulating multiple independent partner webhooks."""

import asyncio
import json
import logging
import os
import sys
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any, Literal, cast

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

_LOG_FORMAT = (
    '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
    '"logger": "%(name)s", "message": "%(message)s"}'
)
logging.basicConfig(
    stream=sys.stdout,
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format=_LOG_FORMAT,
)
logger = logging.getLogger("mock-webhook")

FailureMode = Literal["ok", "error_500", "rate_limit", "timeout", "drop"]

DEFAULT_PARTNERS = ("email", "slack", "billing", "shipping", "crm", "analytics", "alerts")


class MockConfig(BaseModel):
    """Runtime fault-injection configuration."""

    mode: FailureMode = "ok"
    delay_ms: int = Field(default=0, ge=0, le=120000)


_DEFAULT_MODE = cast(FailureMode, os.getenv("MOCK_WEBHOOK_DEFAULT_MODE", "ok"))
_DEFAULT_DELAY_MS = int(os.getenv("MOCK_WEBHOOK_DEFAULT_DELAY_MS", "0"))
_state = MockConfig(mode=_DEFAULT_MODE, delay_ms=_DEFAULT_DELAY_MS)
_partner_overrides: dict[str, MockConfig] = {}

app = FastAPI(title="AutoPulse Mock Flaky Webhook", version="0.2.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check for Docker Compose and Azure Container Apps."""
    return {"status": "alive", "service": "mock-webhook"}


@app.get("/admin/config", response_model=MockConfig)
def get_config() -> MockConfig:
    """Return global default fault-injection settings."""
    return _state


@app.post("/admin/config", response_model=MockConfig)
def update_config(new_config: MockConfig) -> MockConfig:
    """Dynamically change global fault-injection mode and latency without restarting."""
    _state.mode = new_config.mode
    _state.delay_ms = new_config.delay_ms
    logger.info(
        "Updated global mock-webhook config: mode=%s delay_ms=%s",
        _state.mode,
        _state.delay_ms,
    )
    return _state


@app.get("/admin/partners")
def list_partners() -> dict[str, Any]:
    """List standard partner webhook endpoints and their effective settings."""
    names = sorted(set(DEFAULT_PARTNERS) | set(_partner_overrides.keys()))
    return {
        "default": _state.model_dump(),
        "partners": {
            name: {
                "endpoint": f"/webhook/{name}",
                "overridden": name in _partner_overrides,
                "config": _partner_overrides.get(name, _state).model_dump(),
            }
            for name in names
        },
    }


@app.post("/admin/partners/{partner}", response_model=MockConfig)
def set_partner_config(partner: str, new_config: MockConfig) -> MockConfig:
    """Configure an independent failure mode or delay for a specific partner webhook."""
    _partner_overrides[partner] = new_config
    logger.info(
        "Updated partner=%s config: mode=%s delay_ms=%s",
        partner,
        new_config.mode,
        new_config.delay_ms,
    )
    return new_config


@app.delete("/admin/partners/{partner}")
def reset_partner_config(partner: str) -> dict[str, str]:
    """Remove per-partner override so it falls back to global default settings."""
    _partner_overrides.pop(partner, None)
    return {"status": "reset", "partner": partner}


async def _handle_webhook(
    request: Request,
    partner: str,
    mode: FailureMode | None,
    delay_ms: int | None,
) -> Response:
    base_cfg = _partner_overrides.get(partner, _state)
    active_mode = mode or base_cfg.mode
    active_delay_ms = delay_ms if delay_ms is not None else base_cfg.delay_ms

    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        body = {}

    event_id = body.get("event_id", "-")
    job_id = body.get("job_id", "-")
    logger.info(
        "Received webhook partner=%s event_id=%s job_id=%s mode=%s delay_ms=%s",
        partner,
        event_id,
        job_id,
        active_mode,
        active_delay_ms,
    )

    if active_delay_ms > 0:
        await asyncio.sleep(active_delay_ms / 1000.0)

    if active_mode == "timeout":
        await asyncio.sleep(60.0)
        return JSONResponse(
            status_code=200,
            content={"status": "late_ok", "partner": partner, "event_id": event_id},
        )

    if active_mode == "drop":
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
            content={
                "error": "simulated_downstream_failure",
                "partner": partner,
                "event_id": event_id,
            },
        )

    if active_mode == "rate_limit":
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": "5"},
            content={"error": "rate_limited", "partner": partner, "event_id": event_id},
        )

    return JSONResponse(
        status_code=200,
        content={
            "status": "received",
            "partner": partner,
            "event_id": event_id,
            "job_id": job_id,
            "received_at": datetime.now(UTC).isoformat(),
            "echo": json.loads(json.dumps(body, default=str)),
        },
    )


@app.post("/webhook")
async def receive_webhook(
    request: Request,
    mode: FailureMode | None = Query(default=None),
    delay_ms: int | None = Query(default=None, ge=0, le=120000),
) -> Response:
    """Default mock webhook endpoint."""
    return await _handle_webhook(request, partner="default", mode=mode, delay_ms=delay_ms)


@app.post("/webhook/{partner}")
async def receive_partner_webhook(
    partner: str,
    request: Request,
    mode: FailureMode | None = Query(default=None),
    delay_ms: int | None = Query(default=None, ge=0, le=120000),
) -> Response:
    """Independent partner webhook endpoint (e.g. /webhook/email, /webhook/slack)."""
    return await _handle_webhook(request, partner=partner, mode=mode, delay_ms=delay_ms)
