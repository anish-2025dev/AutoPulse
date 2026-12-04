"""Synchronous v1 rule matching and webhook delivery logic."""

import logging
import time
from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.logging import request_id_ctx
from app.models.webhook import DeliveryJob, Event, Rule

logger = logging.getLogger(__name__)


def rule_matches_event(rule_pattern: str, event_type: str) -> bool:
    """Match exact event_type, global wildcard '*', or prefix wildcard 'domain.*'."""
    if rule_pattern == "*":
        return True
    if rule_pattern.endswith(".*"):
        prefix = rule_pattern[:-1]
        return event_type.startswith(prefix)
    return rule_pattern == event_type


def find_matching_rules(db: Session, event_type: str) -> list[Rule]:
    """Return all active rules matching the given event_type."""
    active_rules = db.scalars(select(Rule).where(Rule.is_active.is_(True))).all()
    return [rule for rule in active_rules if rule_matches_event(rule.event_type, event_type)]


def deliver_job_synchronously(
    db: Session,
    job: DeliveryJob,
    event: Event,
    timeout_seconds: float | None = None,
) -> DeliveryJob:
    """Execute one synchronous HTTP POST delivery and persist the outcome.

    Intentionally synchronous in v1: blocks the request worker thread until the
    downstream webhook responds or times out.
    """
    settings = get_settings()
    effective_timeout = (
        timeout_seconds if timeout_seconds is not None else settings.webhook_timeout_seconds
    )

    job.attempt_count += 1
    job.last_attempt_at = datetime.now(UTC)

    body = {
        "event_id": event.id,
        "event_type": event.event_type,
        "source": event.source,
        "payload": event.payload,
        "job_id": job.id,
        "attempt": job.attempt_count,
    }
    headers = {
        "Content-Type": "application/json",
        "X-Request-ID": request_id_ctx.get(),
        "X-AutoPulse-Event-ID": event.id,
        "X-AutoPulse-Job-ID": job.id,
    }

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=effective_timeout) as client:
            response = client.post(job.target_url, json=body, headers=headers)

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        job.latency_ms = elapsed_ms
        job.http_status = response.status_code
        job.response_body = response.text[:1000] if response.text else None

        if 200 <= response.status_code < 300:
            job.status = "succeeded"
            job.error_message = None
        else:
            job.status = "failed"
            job.error_message = f"Downstream returned HTTP {response.status_code}"

    except httpx.RequestError as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        job.latency_ms = elapsed_ms
        job.http_status = None
        job.response_body = None
        job.status = "failed"
        job.error_message = f"{type(exc).__name__}: {exc}"

    db.add(job)
    db.commit()
    db.refresh(job)

    logger.info(
        "Synchronous webhook delivery completed",
        extra={
            "event_id": event.id,
            "job_id": job.id,
            "target_url": job.target_url,
            "delivery_status": job.status,
            "http_status": job.http_status,
            "latency_ms": job.latency_ms,
            "attempt_count": job.attempt_count,
            "error": job.error_message,
        },
    )
    return job
