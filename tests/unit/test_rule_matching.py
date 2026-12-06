"""Unit tests for rule matching logic."""

import pytest

from app.services.delivery import rule_matches_event


@pytest.mark.unit
@pytest.mark.parametrize(
    ("pattern", "event_type", "expected"),
    [
        ("order.created", "order.created", True),
        ("order.created", "order.paid", False),
        ("*", "order.created", True),
        ("*", "payment.failed", True),
        ("order.*", "order.created", True),
        ("order.*", "order.shipped", True),
        ("order.*", "payment.created", False),
        ("order.*", "order", False),
        ("ORDER.CREATED", "order.created", False),
    ],
)
def test_rule_matches_event(pattern: str, event_type: str, expected: bool) -> None:
    """Verify exact, global wildcard, and domain prefix wildcard matching."""
    assert rule_matches_event(pattern, event_type) is expected
