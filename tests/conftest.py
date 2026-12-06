"""Shared environment helpers and fixtures for AutoPulse test layers."""

import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


def get_test_database_url() -> str:
    """Return PostgreSQL URL for integration tests or skip if not configured."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping PostgreSQL integration test")
    return url


def get_test_redis_url() -> str:
    """Return Redis URL for integration tests or skip if not configured."""
    url = os.getenv("TEST_REDIS_URL")
    if not url:
        pytest.skip("TEST_REDIS_URL is not set; skipping Redis integration test")
    return url


def get_api_base_url() -> str:
    """Return live API base URL for smoke/E2E tests or skip if not configured."""
    url = os.getenv("AUTOPULSE_BASE_URL")
    if not url:
        pytest.skip("AUTOPULSE_BASE_URL is not set; skipping live HTTP test")
    return url.rstrip("/")


def get_mock_webhook_base_url() -> str:
    """Return live mock-webhook base URL for E2E tests or skip if not configured."""
    url = os.getenv("MOCK_WEBHOOK_BASE_URL")
    if not url:
        pytest.skip("MOCK_WEBHOOK_BASE_URL is not set; skipping E2E webhook test")
    return url.rstrip("/")


@pytest.fixture
def pg_session() -> Generator[Session, None, None]:
    """Provide a PostgreSQL session wrapped in a rolled-back transaction per test."""
    url = get_test_database_url()
    engine = create_engine(url, pool_pre_ping=True)
    connection = engine.connect()
    transaction = connection.begin()
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=connection)
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()
