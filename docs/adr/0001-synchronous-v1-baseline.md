# ADR 0001: Intentionally Synchronous v1 Baseline Behind Nginx

- **Status:** Accepted
- **Date:** 2026-12-04
- **Module:** Module 1

## Context
AutoPulse's end-state requires decoupled ingestion, durable queuing, background workers, idempotency, rate limiting, circuit breakers, and dead-letter queues. Starting directly with the full distributed architecture would hide why each reliability pattern exists and prevent meaningful before/after comparisons.

## Decision
1. Implement v1 as a minimal synchronous FastAPI application (`POST /events` delivers webhooks inline using synchronous SQLAlchemy and synchronous `httpx.Client`).
2. Expose the API exclusively through an Nginx reverse proxy with a deliberately short `proxy_read_timeout` (`5s`) relative to the API's outbound webhook timeout (`15s`).
3. Keep separate liveness (`/health/live`) and readiness (`/health/ready`) endpoints alongside `/health`.
4. Provision `redis` in `docker-compose.yml` for network/DNS inspection only, leaving it unused until later modules.
5. Omit worker code (`app/workers/`) and `Dockerfile.worker` until Module 7.

## Consequences
- **Positive:** Simple codebase; directly demonstrates worker-thread blocking, `504` proxy-vs-backend divergence, and dependency readiness failures.
- **Negative (Intentional):** Vulnerable to cascading latency, timeouts, and duplicate submissions under retries—all measured and fixed in later modules.
