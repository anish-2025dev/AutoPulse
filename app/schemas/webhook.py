"""Pydantic v2 contracts for AutoPulse API endpoints."""

from datetime import datetime
from typing import Any

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field


class RuleCreate(BaseModel):
    """Payload to register a webhook routing rule."""

    name: str = Field(..., min_length=1, max_length=120)
    event_type: str = Field(..., min_length=1, max_length=120)
    target_url: AnyHttpUrl
    is_active: bool = True
    timeout_seconds: float | None = Field(default=None, gt=0, le=120)
    description: str | None = Field(default=None, max_length=255)


class RuleResponse(BaseModel):
    """Serialized routing rule."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    event_type: str
    target_url: str
    is_active: bool
    timeout_seconds: float | None
    description: str | None = None
    created_at: datetime


class EventCreate(BaseModel):
    """Payload to ingest an event for synchronous webhook delivery."""

    event_type: str = Field(..., min_length=1, max_length=120)
    source: str = Field(..., min_length=1, max_length=120)
    payload: dict[str, Any] = Field(default_factory=dict)


class JobResponse(BaseModel):
    """Serialized delivery job state."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    rule_id: str
    target_url: str
    status: str
    attempt_count: int
    http_status: int | None
    latency_ms: float | None
    response_body: str | None
    error_message: str | None
    last_attempt_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EventIngestResponse(BaseModel):
    """Response returned after ingesting and synchronously dispatching an event."""

    event_id: str
    event_type: str
    source: str
    matched_rules: int
    jobs: list[JobResponse]


class LivenessResponse(BaseModel):
    """Process liveness response."""

    status: str
    service: str


class HealthResponse(BaseModel):
    """Readiness and summary health response."""

    status: str
    service: str
    environment: str
    checks: dict[str, str]
    detail: str | None = None
