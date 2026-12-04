# AutoPulse Architecture

## Version 1 — Intentionally Synchronous Baseline (Module 1)

```text
+--------+      HTTP :80       +-------+     HTTP :8000     +---------------+
| Client | ------------------> | Nginx | -----------------> | autopulse-api |
+--------+   X-Request-ID      +-------+  proxy_read 5s     +---------------+
                                                               |         |
                                                SQLAlchemy     |         | Sync httpx POST
                                                (psycopg)      |         | (timeout 15s)
                                                               v         v
                                                        +----------+  +--------------+
                                                        | postgres |  | mock-webhook |
                                                        |  :5432   |  |    :8001     |
                                                        +----------+  +--------------+

Provisioned in Compose (unused in v1):
+-------+
| redis | (:6379)
+-------+
```

### Key Characteristics of v1
1. **Tight coupling between ingestion and delivery:** `POST /events` writes the event and executes outbound webhook HTTP requests inside the client request thread before returning.
2. **Thread-pool exhaustion risk:** A slow downstream target holds a FastAPI worker thread hostage for up to `WEBHOOK_TIMEOUT_SECONDS`.
3. **Proxy vs backend disconnect:** Nginx enforces `proxy_read_timeout 5s`. If a webhook takes 8 seconds, Nginx returns `504 Gateway Timeout` to the client at 5s, while FastAPI finishes the HTTP call and commits the job at 8s.
4. **No automated retries, idempotency, rate limiting, or DLQ:** Failed deliveries must be manually replayed via `POST /jobs/{id}/replay`.

*(This baseline will be broken under load and progressively replaced with an asynchronous broker + worker architecture in Module 7.)*
