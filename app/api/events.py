"""Event ingestion endpoint (intentionally synchronous in v1)."""

import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.webhook import DeliveryJob, Event
from app.schemas.webhook import EventCreate, EventIngestResponse, JobResponse
from app.services.delivery import deliver_job_synchronously, find_matching_rules

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventIngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_event(payload: EventCreate, db: Session = Depends(get_db)) -> EventIngestResponse:
    """Persist an incoming event and synchronously deliver to all matching rules."""
    event = Event(
        event_type=payload.event_type,
        source=payload.source,
        payload=payload.payload,
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    matching_rules = find_matching_rules(db, event.event_type)
    logger.info(
        "Event ingested",
        extra={
            "event_id": event.id,
            "event_type": event.event_type,
            "matched_rules": len(matching_rules),
        },
    )

    jobs: list[DeliveryJob] = []
    for rule in matching_rules:
        job = DeliveryJob(
            event_id=event.id,
            rule_id=rule.id,
            target_url=rule.target_url,
            status="pending",
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        completed_job = deliver_job_synchronously(
            db=db,
            job=job,
            event=event,
            timeout_seconds=rule.timeout_seconds,
        )
        jobs.append(completed_job)

    return EventIngestResponse(
        event_id=event.id,
        event_type=event.event_type,
        source=event.source,
        matched_rules=len(matching_rules),
        jobs=[JobResponse.model_validate(j) for j in jobs],
    )
