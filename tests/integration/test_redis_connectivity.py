"""Integration test verifying Redis service connectivity."""

import pytest
import redis

from tests.conftest import get_test_redis_url


@pytest.mark.integration
def test_redis_ping_and_roundtrip() -> None:
    """Verify Redis responds to PING and stores/expires keys cleanly."""
    client = redis.Redis.from_url(get_test_redis_url(), decode_responses=True)
    try:
        assert client.ping() is True
        client.set("autopulse:integration:probe", "ok", ex=30)
        assert client.get("autopulse:integration:probe") == "ok"
        client.delete("autopulse:integration:probe")
    finally:
        client.close()  # type: ignore[no-untyped-call]
