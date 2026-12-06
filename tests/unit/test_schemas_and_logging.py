"""Unit tests for Pydantic boundary validation and structured JSON logging."""

import json
import logging

import pytest
from pydantic import ValidationError

from app.core.logging import JsonFormatter, request_id_ctx
from app.schemas.webhook import EventCreate, RuleCreate


@pytest.mark.unit
def test_rule_create_accepts_valid_payload_and_optional_description() -> None:
    """Verify RuleCreate accepts valid data including Expand-phase description."""
    rule = RuleCreate.model_validate(
        {
            "name": "orders-webhook",
            "event_type": "order.*",
            "target_url": "https://example.com/hook",
            "timeout_seconds": 10.0,
            "description": "Notifies billing service",
        }
    )
    assert rule.name == "orders-webhook"
    assert str(rule.target_url) == "https://example.com/hook"
    assert rule.description == "Notifies billing service"


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad_payload",
    [
        {"name": "", "event_type": "order.created", "target_url": "https://example.com"},
        {"name": "bad-url", "event_type": "order.created", "target_url": "not-a-url"},
        {
            "name": "bad-timeout-zero",
            "event_type": "order.created",
            "target_url": "https://example.com",
            "timeout_seconds": 0,
        },
        {
            "name": "bad-timeout-huge",
            "event_type": "order.created",
            "target_url": "https://example.com",
            "timeout_seconds": 300,
        },
    ],
)
def test_rule_create_rejects_invalid_boundaries(bad_payload: dict[str, object]) -> None:
    """Negative and boundary tests for RuleCreate validation."""
    with pytest.raises(ValidationError):
        RuleCreate.model_validate(bad_payload)


@pytest.mark.unit
def test_event_create_defaults_empty_payload() -> None:
    """Verify EventCreate defaults payload to an empty dictionary."""
    event = EventCreate(event_type="user.signup", source="auth-service")
    assert event.payload == {}


@pytest.mark.unit
def test_json_formatter_includes_request_id() -> None:
    """Verify structured JSON log formatter injects active request_id from ContextVar."""
    formatter = JsonFormatter()
    token = request_id_ctx.set("req-abc-123")
    try:
        record = logging.LogRecord(
            name="autopulse.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="hello world",
            args=(),
            exc_info=None,
        )
        parsed = json.loads(formatter.format(record))
        assert parsed["message"] == "hello world"
        assert parsed["request_id"] == "req-abc-123"
        assert parsed["level"] == "INFO"
    finally:
        request_id_ctx.reset(token)
