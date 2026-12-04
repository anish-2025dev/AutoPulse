# AutoPulse

**Fault-Tolerant Event, Webhook & Automation Engine** — a hands-on DevOps, Azure Cloud, CI/CD, Testing, Observability, and System Design engineering laboratory.

See [docs/ROADMAP.md](docs/ROADMAP.md) for the complete learning plan, module gates, and operational safety rules.

---

## Current Status: Module 1 — Linux Foundations, Reverse Proxy, Naive App v1 & Docker

Module 1 establishes the **intentionally synchronous v1 baseline**:

```text
Client ─▶ Nginx (:80) ─▶ AutoPulse FastAPI (:8000) ─▶ PostgreSQL (:5432)
                                  │
                                  ▼ (synchronous HTTP POST inside request)
                         Mock Flaky Webhook (:8001)
```

> **Note:** Redis is provisioned in `docker-compose.yml` early so we can inspect service discovery and health checks, but it is **unused in v1**. Background workers (`app/workers/`, `docker/Dockerfile.worker`) are intentionally omitted until Module 7.

---

## Quick Start (Module 1)

### 1. Configure Environment
```bash
cp .env.example .env
```

### 2. Start the Stack with Docker Compose
```bash
docker compose -f docker/docker-compose.yml --env-file .env up --build -d
```

### 3. Verify Health & Endpoints
```bash
# Liveness & Readiness via Nginx
curl -i http://localhost/health/live
curl -i http://localhost/health/ready
curl -s http://localhost/health | jq .

# Create a routing rule pointing to the mock webhook target
curl -s -X POST http://localhost/rules \
  -H "Content-Type: application/json" \
  -d '{
    "name": "order-created-webhook",
    "event_type": "order.created",
    "target_url": "http://mock-webhook:8001/webhook",
    "is_active": true
  }' | jq .

# Send an event (delivered synchronously)
curl -s -X POST http://localhost/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "order.created",
    "source": "checkout-service",
    "payload": {"order_id": "ord-1001", "amount": 49.99}
  }' | jq .

# Inspect delivery jobs
curl -s http://localhost/jobs | jq .
```

### 4. Tear Down (Keeping Postgres Volume)
```bash
docker compose -f docker/docker-compose.yml down
```

To also remove volumes:
```bash
docker compose -f docker/docker-compose.yml down -v
```

---

## Repository Layout (Module 1)

- `app/` — Minimal synchronous FastAPI v1 application
- `bots/chaos_bots/flaky_webhook/` — Configurable mock webhook target (`200`, `429`, `500`, delays, drops)
- `docker/` — Multi-stage `Dockerfile.api`, `Dockerfile.mock-webhook`, `nginx.conf`, and `docker-compose.yml`
- `docs/` — Roadmap, architecture overview, ADRs, and operational runbooks

---

## Module 1 Gate Checklist

- [ ] Fundamentals, tradeoffs, and interview Q&As reviewed
- [ ] Stack boots cleanly with `docker compose -f docker/docker-compose.yml --env-file .env up --build`
- [ ] Containers run as non-root (`id` check inside `autopulse-api`) and handle `SIGTERM` gracefully
- [ ] Labs 1–6 completed (504 proxy timeout vs backend continuation, Postgres outage on `/health/ready`, volume persistence, DNS/network inspection, DB misconfig debugging)
- [ ] Evidence recorded and confirmed before starting Module 2
