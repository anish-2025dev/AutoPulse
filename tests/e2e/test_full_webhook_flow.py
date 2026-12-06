"""End-to-end tests across live AutoPulse API, database, and mock webhook target."""

import os
import uuid

import httpx
import pytest

from tests.conftest import get_api_base_url, get_mock_webhook_base_url


@pytest.mark.e2e
def test_full_event_delivery_failure_and_replay() -> None:
    """Verify success delivery, 500 failure tracking, recovery, and manual replay end-to-end."""
    api_url = get_api_base_url()
    mock_url = get_mock_webhook_base_url()
    # Inside Docker Compose, API reaches mock-webhook via service DNS; externally they may share localhost.
    webhook_target = os.getenv("E2E_WEBHOOK_TARGET_URL", f"{mock_url}/webhook")

    unique = uuid.uuid4().hex[:8]
    event_type = f"e2e.order.{unique}"
    rule_name = f"e2e-rule-{unique}"

    with httpx.Client(timeout=20.0) as client:
        # 1. Ensure mock webhook is healthy
        cfg_ok = client.post(f"{mock_url}/admin/config", json={"mode": "ok", "delay_ms": 0})
        assert cfg_ok.status_code == 200

        # 2. Register rule
        rule_resp = client.post(
            f"{api_url}/rules",
            json={
                "name": rule_name,
                "event_type": event_type,
                "target_url": webhook_target,
                "description": "E2E test rule",
            },
        )
        assert rule_resp.status_code == 201

        # 3. Happy path delivery
        ok_event = client.post(
            f"{api_url}/events",
            json={"event_type": event_type, "source": "e2e-suite", "payload": {"id": 1}},
        )
        assert ok_event.status_code == 201
        ok_body = ok_event.json()
        assert ok_body["matched_rules"] == 1
        assert ok_body["jobs"][0]["status"] == "succeeded"
        assert ok_body["jobs"][0]["http_status"] == 200

        # 4. Inject 500 error in mock webhook and verify failure recording
        cfg_fail = client.post(
            f"{mock_url}/admin/config", json={"mode": "error_500", "delay_ms": 0}
        )
        assert cfg_fail.status_code == 200

        fail_event = client.post(
            f"{api_url}/events",
            json={"event_type": event_type, "source": "e2e-suite", "payload": {"id": 2}},
        )
        assert fail_event.status_code == 201
        failed_job = fail_event.json()["jobs"][0]
        assert failed_job["status"] == "failed"
        assert failed_job["http_status"] == 500

        # 5. Restore mock webhook and replay the failed job
        client.post(f"{mock_url}/admin/config", json={"mode": "ok", "delay_ms": 0})
        replay_resp = client.post(f"{api_url}/jobs/{failed_job['id']}/replay")
        assert replay_resp.status_code == 200
        replayed = replay_resp.json()
        assert replayed["status"] == "succeeded"
        assert replayed["attempt_count"] == 2


@pytest.mark.e2e
def test_multi_partner_fanout_partial_failure_and_replay() -> None:
    """Fan out one event to 7 distinct partner webhooks; fail only slack, then replay it."""
    api_url = get_api_base_url()
    mock_url = get_mock_webhook_base_url()
    webhook_base = os.getenv("E2E_WEBHOOK_BASE_URL", mock_url).rstrip("/")

    partners = ["email", "slack", "billing", "shipping", "crm", "analytics", "alerts"]
    unique = uuid.uuid4().hex[:8]
    event_type = f"e2e.fanout.{unique}"

    with httpx.Client(timeout=20.0) as client:
        client.post(f"{mock_url}/admin/config", json={"mode": "ok", "delay_ms": 0})
        for partner in partners:
            client.delete(f"{mock_url}/admin/partners/{partner}")
            resp = client.post(
                f"{api_url}/rules",
                json={
                    "name": f"fanout-{partner}-{unique}",
                    "event_type": event_type,
                    "target_url": f"{webhook_base}/webhook/{partner}",
                    "description": f"Fanout rule for {partner}",
                },
            )
            assert resp.status_code == 201

        # Break only 'slack' and add mild latency to 'analytics'
        client.post(f"{mock_url}/admin/partners/slack", json={"mode": "error_500", "delay_ms": 0})
        client.post(f"{mock_url}/admin/partners/analytics", json={"mode": "ok", "delay_ms": 100})

        try:
            event_resp = client.post(
                f"{api_url}/events",
                json={"event_type": event_type, "source": "e2e-fanout", "payload": {"id": 99}},
            )
            assert event_resp.status_code == 201
            body = event_resp.json()
            assert body["matched_rules"] == 7
            assert len(body["jobs"]) == 7

            succeeded = [j for j in body["jobs"] if j["status"] == "succeeded"]
            failed = [j for j in body["jobs"] if j["status"] == "failed"]
            assert len(succeeded) == 6
            assert len(failed) == 1
            assert failed[0]["target_url"].endswith("/webhook/slack")

            # Fix slack and replay only the failed job
            client.delete(f"{mock_url}/admin/partners/slack")
            replay = client.post(f"{api_url}/jobs/{failed[0]['id']}/replay")
            assert replay.status_code == 200
            assert replay.json()["status"] == "succeeded"
            assert replay.json()["attempt_count"] == 2
        finally:
            for partner in partners:
                client.delete(f"{mock_url}/admin/partners/{partner}")
