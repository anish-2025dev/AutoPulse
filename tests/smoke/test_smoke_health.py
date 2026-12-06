"""Fast post-deployment smoke tests for live AutoPulse endpoints."""

import httpx
import pytest

from tests.conftest import get_api_base_url


@pytest.mark.smoke
def test_smoke_health_and_critical_endpoints() -> None:
    """Verify liveness, readiness (DB reachable), summary health, and GET /rules."""
    api_url = get_api_base_url()
    with httpx.Client(timeout=15.0) as client:
        live = client.get(f"{api_url}/health/live")
        assert live.status_code == 200
        assert live.json()["status"] == "alive"

        ready = client.get(f"{api_url}/health/ready")
        assert ready.status_code == 200
        ready_body = ready.json()
        assert ready_body["status"] == "healthy"
        assert ready_body["checks"]["database"] == "up"

        summary = client.get(f"{api_url}/health")
        assert summary.status_code == 200

        rules = client.get(f"{api_url}/rules")
        assert rules.status_code == 200
        assert isinstance(rules.json(), list)
