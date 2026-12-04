"""Delivery job inspection and manual synchronous replay endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.webhook import DeliveryJob
from app.schemas.webhook import JobResponse
from app.services.delivery import deliver_job_synchronously

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobResponse])
def list_jobs(
    status_filter: str | None = Query(default=None, alias="status"),
    event_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[DeliveryJob]:
    """List recent webhook delivery jobs with optional status and event filters."""
    stmt = select(DeliveryJob).order_by(DeliveryJob.created_at.desc()).limit(limit)
    if status_filter is not None:
        stmt = stmt.where(DeliveryJob.status == status_filter)
    if event_id is not None:
        stmt = stmt.where(DeliveryJob.event_id == event_id)
    return list(db.scalars(stmt).all())


@router.post("/{job_id}/replay", response_model=JobResponse)
def replay_job(job_id: str, db: Session = Depends(get_db)) -> DeliveryJob:
    """Synchronously replay an existing delivery job."""
    job = db.get(DeliveryJob, job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Delivery job '{job_id}' not found",
        )

    timeout_seconds = job.rule.timeout_seconds if job.rule is not None else None
    return deliver_job_synchronously(
        db=db,
        job=job,
        event=job.event,
        timeout_seconds=timeout_seconds,
    )
