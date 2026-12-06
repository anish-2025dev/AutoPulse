"""Integration tests against real PostgreSQL and Alembic migrations."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.webhook import DeliveryJob, Event, Rule
from tests.conftest import get_test_database_url

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.integration
def test_alembic_upgrade_downgrade_roundtrip(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify Alembic migrations upgrade to head, downgrade 1 step, and re-upgrade cleanly."""
    db_url = get_test_database_url()
    monkeypatch.setenv("DATABASE_URL", db_url)

    from app.config import get_settings

    get_settings.cache_clear()
    alembic_cfg = Config(str(REPO_ROOT / "alembic.ini"))

    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "-1")
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy import create_engine

    engine = create_engine(db_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {"rules", "events", "delivery_jobs", "alembic_version"}.issubset(tables)
        rule_cols = {col["name"] for col in inspector.get_columns("rules")}
        assert "description" in rule_cols
    finally:
        engine.dispose()
        get_settings.cache_clear()


@pytest.mark.integration
def test_rule_unique_name_constraint(pg_session: Session) -> None:
    """Verify PostgreSQL enforces unique rule names inside an isolated transaction."""
    rule_1 = Rule(
        name="unique-rule-check",
        event_type="order.created",
        target_url="https://example.com/1",
    )
    pg_session.add(rule_1)
    pg_session.flush()

    rule_2 = Rule(
        name="unique-rule-check",
        event_type="order.paid",
        target_url="https://example.com/2",
    )
    pg_session.add(rule_2)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


@pytest.mark.integration
def test_event_rule_job_foreign_keys(pg_session: Session) -> None:
    """Verify Event, Rule, and DeliveryJob relationships persist cleanly in PostgreSQL."""
    rule = Rule(
        name="fk-test-rule",
        event_type="order.*",
        target_url="https://example.com/hook",
        description="Integration FK check",
    )
    event = Event(
        event_type="order.created",
        source="integration-test",
        payload={"amount": 42},
    )
    pg_session.add_all([rule, event])
    pg_session.flush()

    job = DeliveryJob(
        event_id=event.id,
        rule_id=rule.id,
        target_url=rule.target_url,
        status="pending",
    )
    pg_session.add(job)
    pg_session.flush()

    assert job.event.id == event.id
    assert job.rule.description == "Integration FK check"
