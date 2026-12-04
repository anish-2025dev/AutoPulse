# Module 1 Runbook — Local Operations, Verification & Break-and-Fix Labs

## Stack Startup
```bash
cp .env.example .env
docker compose -f docker/docker-compose.yml --env-file .env up --build -d
docker compose -f docker/docker-compose.yml ps
```

## Health & Smoke Verification
```bash
# Liveness (process alive, ignores DB)
curl -i http://localhost/health/live

# Readiness (checks PostgreSQL SELECT 1)
curl -i http://localhost/health/ready

# Summary health
curl -s http://localhost/health | jq .
```

---

## Break-and-Fix Labs (Module 1)

### Lab 1: Proxy Timeout (`504`) vs Backend Continuation
1. Ensure a rule exists pointing to `http://mock-webhook:8001/webhook`:
   ```bash
   curl -s -X POST http://localhost/rules \
     -H "Content-Type: application/json" \
     -d '{"name":"lab1-rule","event_type":"order.created","target_url":"http://mock-webhook:8001/webhook"}' | jq .
   ```
2. Configure `mock-webhook` to sleep `8000ms` (longer than Nginx `proxy_read_timeout 5s`, shorter than API `WEBHOOK_TIMEOUT_SECONDS 15.0`):
   ```bash
   curl -s -X POST http://localhost:8001/admin/config \
     -H "Content-Type: application/json" \
     -d '{"mode":"ok","delay_ms":8000}' | jq .
   ```
3. Send an event with a traceable `X-Request-ID`:
   ```bash
   curl -i -X POST http://localhost/events \
     -H "Content-Type: application/json" \
     -H "X-Request-ID: lab1-timeout-test" \
     -d '{"event_type":"order.created","source":"lab1","payload":{"id":1}}'
   ```
   - **Expected at ~5s:** Nginx returns `504 Gateway Time-out`.
4. Wait 5 more seconds, then inspect API logs and `/jobs`:
   ```bash
   docker logs autopulse-api | grep lab1-timeout-test
   curl -s http://localhost/jobs | jq '.[0]'
   ```
   - **Observation:** Even though Nginx disconnected the client at 5s, FastAPI finished the synchronous webhook call at ~8s and persisted `status: "succeeded"`.
5. Reset `mock-webhook`:
   ```bash
   curl -s -X POST http://localhost:8001/admin/config \
     -H "Content-Type: application/json" \
     -d '{"mode":"ok","delay_ms":0}' | jq .
   ```

### Lab 2: PostgreSQL Outage & Liveness vs Readiness
1. Stop PostgreSQL:
   ```bash
   docker compose -f docker/docker-compose.yml stop postgres
   ```
2. Inspect probes and API behavior:
   ```bash
   curl -i http://localhost/health/live    # Still 200 OK (process is alive)
   curl -i http://localhost/health/ready   # 503 Service Unavailable (DB unreachable)
   curl -i http://localhost/health         # 503 Service Unavailable
   curl -i http://localhost/rules          # 500 error; check docker logs autopulse-api
   ```
3. Recover PostgreSQL:
   ```bash
   docker compose -f docker/docker-compose.yml start postgres
   ```

### Lab 3: Persistence Across Container Restarts
1. Confirm rules/events exist via `curl -s http://localhost/jobs | jq .`.
2. Recreate containers without `-v`:
   ```bash
   docker compose -f docker/docker-compose.yml down
   docker compose -f docker/docker-compose.yml up -d
   ```
3. Verify rules and jobs are still present (stored in named volume `postgres_data`).

### Lab 4: Docker Network, DNS & Socket Inspection
```bash
docker network ls
docker network inspect docker_autopulse-net
docker exec autopulse-nginx getent hosts autopulse-api postgres redis mock-webhook
docker exec autopulse-nginx nc -zv postgres 5432
docker exec autopulse-nginx nc -zv redis 6379
```

### Lab 5: Misconfigured DB Credentials / Hostname
1. Temporarily point `DATABASE_URL` in `.env` to a wrong host (e.g. `postgres-wrong`) or wrong password.
2. Recreate `autopulse-api`:
   ```bash
   docker compose -f docker/docker-compose.yml --env-file .env up -d autopulse-api
   docker logs --tail 50 autopulse-api
   ```
3. Diagnose the `OperationalError` from structured JSON logs, restore `.env`, and run `up -d autopulse-api`.

### Lab 6: Non-Root Container User & Graceful `SIGTERM` Shutdown
1. Verify non-root execution:
   ```bash
   docker exec autopulse-api id
   # Expected: uid=10001(appuser) gid=10001(appgroup) groups=10001(appgroup)
   ```
2. Verify PID 1 and graceful shutdown on `SIGTERM`:
   ```bash
   docker exec autopulse-api ps aux
   docker compose -f docker/docker-compose.yml stop -t 15 autopulse-api
   docker logs --tail 20 autopulse-api
   # Look for "Shutting down AutoPulse API gracefully; disposing database connections"
   ```
