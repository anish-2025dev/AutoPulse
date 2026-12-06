"""Unit tests for multi-partner mock webhook routing and independent fault modes."""

import pytest
from fastapi.testclient import TestClient

from bots.chaos_bots.flaky_webhook.main import DEFAULT_PARTNERS, app


@pytest.mark.unit
def test_default_partners_listed_and_isolated() -> None:
    """Verify 7 default partners exist and individual failure overrides stay isolated."""
    client = TestClient(app)
    try:
        listing = client.get("/admin/partners")
        assert listing.status_code == 200
        partners = listing.json()["partners"]
        for name in DEFAULT_PARTNERS:
            assert name in partners

        # Break only 'slack', keep 'email' and 'billing' healthy
        set_slack = client.post("/admin/partners/slack", json={"mode": "error_500", "delay_ms": 0})
        assert set_slack.status_code == 200

        slack_resp = client.post("/webhook/slack", json={"event_id": "e-1"})
        email_resp = client.post("/webhook/email", json={"event_id": "e-1"})
        billing_resp = client.post("/webhook/billing", json={"event_id": "e-1"})

        assert slack_resp.status_code == 500
        assert slack_resp.json()["partner"] == "slack"
        assert email_resp.status_code == 200
        assert email_resp.json()["partner"] == "email"
        assert billing_resp.status_code == 200
    finally:
        client.delete("/admin/partners/slack")


@pytest.mark.unit
def test_partner_rate_limit_includes_retry_after_header() -> None:
    """Verify rate_limit mode returns 429 with Retry-After header for a specific partner."""
    client = TestClient(app)
    try:
        client.post("/admin/partners/crm", json={"mode": "rate_limit", "delay_ms": 0})
        resp = client.post("/webhook/crm", json={"event_id": "e-2"})
        assert resp.status_code == 429
        assert resp.headers["Retry-After"] == "5"
    finally:
        client.delete("/admin/partners/crm")
