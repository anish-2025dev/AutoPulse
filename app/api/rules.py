"""Routing rule management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.webhook import Rule
from app.schemas.webhook import RuleCreate, RuleResponse

router = APIRouter(prefix="/rules", tags=["rules"])


@router.post("", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(payload: RuleCreate, db: Session = Depends(get_db)) -> Rule:
    """Register a new event routing rule."""
    rule = Rule(
        name=payload.name,
        event_type=payload.event_type,
        target_url=str(payload.target_url),
        is_active=payload.is_active,
        timeout_seconds=payload.timeout_seconds,
        description=payload.description,
    )
    db.add(rule)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Rule with name '{payload.name}' already exists",
        ) from exc

    db.refresh(rule)
    return rule


@router.get("", response_model=list[RuleResponse])
def list_rules(db: Session = Depends(get_db)) -> list[Rule]:
    """List all configured routing rules."""
    return list(db.scalars(select(Rule).order_by(Rule.created_at.desc())).all())
