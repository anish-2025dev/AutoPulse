"""Unit tests for synchronous webhook delivery using mocked HTTP transport."""

from typing import Any

import httpx
import pytest

from app.models.webhook import DeliveryJob, Event
from app.services import delivery as delivery_module


class _DummySession:
    """Minimal SQLAlchemy Session stub for isolated delivery unit tests."""

    def __init__(self) -> None:
        self.committed = False

    def add(self, _obj: object) -> None:
        pass

    def commit(self) -> None:
        self.committed = True

    def refresh(self, _obj: object) -> None:
        pass


def _make_event_and_job() -> tuple[Event, DeliveryJob]:
    event = Event(
        id="evt-1",
        event_type="order.created",
        source="unit-test",
        payload={"order_id": "101"},
    )
    job = DeliveryJob(
        id="job-1",
        event_id="evt-1",
        rule_id="rule-1",
        target_url="https://partner.example/webhook",
        status="pending",
        attempt_count=0,
    )
    return event, job


@pytest.mark.unit
def test_deliver_job_marks_succeeded_on_200(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify HTTP 2xx marks job succeeded and clears error_message."""

    class _FakeResponse:
        status_code = 200
        text = '{"ok":true}'

    class _FakeClient:
        def __init__(self, timeout: float) -> None:
            self.timeout = timeout

        def __enter__(self) -> "_FakeClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def post(self, _url: str, json: dict[str, Any], headers: dict[str, str]) -> _FakeResponse:
            assert json["event_id"] == "evt-1"
            assert headers["X-AutoPulse-Job-ID"] == "job-1"
            return _FakeResponse()

    monkeypatch.setattr(delivery_module.httpx, "Client", _FakeClient)
    db = _DummySession()
    event, job = _make_event_and_job()

    result = delivery_module.deliver_job_synchronously(
        db=db,  # type: ignore[arg-type]
        job=job,
        event=event,
    )
    assert result.status == "succeeded"
    assert result.http_status == 200
    assert result.attempt_count == 1
    assert result.error_message is None
    assert db.committed is True


@pytest.mark.unit
@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_deliver_job_marks_failed_on_non_2xx(
    monkeypatch: pytest.MonkeyPatch, status_code: int
) -> None:
    """Verify HTTP 4xx/5xx responses mark the job failed with status details."""

    class _FakeResponse:
        def __init__(self, code: int) -> None:
            self.status_code = code
            self.text = "error"

    class _FakeClient:
        def __init__(self, timeout: float) -> None:
            self.timeout = timeout

        def __enter__(self) -> "_FakeClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def post(self, _url: str, json: dict[str, Any], headers: dict[str, str]) -> _FakeResponse:
            return _FakeResponse(status_code)

    monkeypatch.setattr(delivery_module.httpx, "Client", _FakeClient)
    event, job = _make_event_and_job()

    result = delivery_module.deliver_job_synchronously(
        db=_DummySession(),  # type: ignore[arg-type]
        job=job,
        event=event,
    )
    assert result.status == "failed"
    assert result.http_status == status_code
    assert f"HTTP {status_code}" in (result.error_message or "")


@pytest.mark.unit
def test_deliver_job_handles_timeout_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify network timeouts are caught and saved as failed jobs."""

    class _FakeClient:
        def __init__(self, timeout: float) -> None:
            self.timeout = timeout

        def __enter__(self) -> "_FakeClient":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def post(self, _url: str, json: dict[str, Any], headers: dict[str, str]) -> None:
            raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(delivery_module.httpx, "Client", _FakeClient)
    event, job = _make_event_and_job()

    result = delivery_module.deliver_job_synchronously(
        db=_DummySession(),  # type: ignore[arg-type]
        job=job,
        event=event,
        timeout_seconds=1.0,
    )
    assert result.status == "failed"
    assert result.http_status is None
    assert "ReadTimeout" in (result.error_message or "")
