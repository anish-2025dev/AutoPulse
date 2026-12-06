"""Integration tests exercising FastAPI endpoints against a real PostgreSQL session."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app


@pytest.mark.integration
def test_create_rule_duplicate_returns_409(pg_session: Session) -> None:
    """Verify POST /rules returns 201 on first create and 409 Conflict on duplicate name."""

    def _override_db() -> Generator[Session, None, None]:
        yield pg_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        payload = {
            "name": "integration-dup-rule",
            "event_type": "order.created",
            "target_url": "https://example.com/hook",
            "description": "Created by integration test",
        }
        first = client.post("/rules", json=payload)
        assert first.status_code == 201
        assert first.json()["description"] == "Created by integration test"

        second = client.post("/rules", json=payload)
        assert second.status_code == 409
    finally:
        app.dependency_overrides.clear()


@pytest.mark.integration
def test_replay_missing_job_returns_404(pg_session: Session) -> None:
    """Verify POST /jobs/{id}/replay returns 404 when job does not exist."""

    def _override_db() -> Generator[Session, None, None]:
        yield pg_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        resp = client.post("/jobs/non-existent-job-id/replay")
        assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()
