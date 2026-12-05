# AutoPulse — Module 1 Summary (Plain-English Cloud Edition)

## 1. What Is AutoPulse?
AutoPulse is a **webhook delivery manager**. When something happens in an app (like `"order.created"`), AutoPulse checks which external services subscribed to that event (**Rules**), sends them an HTTP notification (**Webhook**), and records whether each delivery succeeded or failed (**Jobs**).

In **Module 1 (v1)**, AutoPulse is intentionally simple and **synchronous** ("wait-while-it-runs") so we can observe real-world failure modes before engineering fixes in later modules.

---

## 2. What We Built & Deployed in the Cloud

Instead of running only on a local laptop, we ran Stage 1 completely in the cloud using a cost-safe Azure setup:

| Piece | Simple Role | Where It Lives |
|---|---|---|
| **GitHub + Actions** | Notebook + automatic factory that builds Docker images | `.github/workflows/build-push-acr.yml` |
| **Azure Container Registry (`autopulseanish01`)** | Private warehouse storing our built container images (`autopulse-api:v1`, `mock-webhook:v1`) | Azure (`eastasia`, Basic SKU) |
| **Azure Container Apps (`autopulse-env`)** | Shared apartment building for our running containers (scales to `0` when idle) | Azure (`eastasia`) |
| **Azure Ingress** | Front-door receptionist handling HTTPS and waking sleeping containers | Built into Container Apps |
| **`autopulse-api`** | The waiter/manager: receives events, checks Neon DB rules, sends webhooks, saves job status | `app/` (`port 8000`, non-root `UID 10001`) |
| **Neon PostgreSQL** | Free serverless filing cabinet storing `rules`, `events`, and `delivery_jobs` over SSL | Neon Cloud (`postgresql+psycopg://`) |
| **`mock-webhook`** | Fake "moody partner" server for simulating `200`, `500`, `429`, slow delays, timeouts, and drops | `bots/chaos_bots/flaky_webhook/` (`port 8001`) |

*(Note: `docker/nginx.conf` and `docker/docker-compose.yml` are also in the repo for local multi-container runs; in Azure Container Apps, Azure's built-in Ingress takes over Nginx's front-door role.)*

---

## 3. How One Request Flows (`POST /events`)

1. **Browser → Azure Ingress:** You send `POST /events` over HTTPS.
2. **Ingress → `autopulse-api`:** Azure checks SSL, wakes the container if sleeping, and forwards to port `8000`.
3. **`autopulse-api` → Neon DB:** Saves the `Event` row and looks up matching active `Rules`.
4. **`autopulse-api` → `mock-webhook` ("Frozen Waiter" Step):** For each matched rule, `autopulse-api` calls `target_url` **while your browser waits**.
5. **`mock-webhook` → `autopulse-api`:** Partner responds (`200`, `500`, slow delay, or timeout at `15s`).
6. **`autopulse-api` → Neon DB → Browser:** Saves the `DeliveryJob` result (`succeeded` / `failed`, `http_status`, `latency_ms`) and finally replies `201 Created`.

---

## 4. Real Cloud & DevOps Lessons We Solved Today

1. **Catching hidden Azure cost leaks:** An old `jobbot-rg` was still billing daily (~₹477 under Virtual Network) even though the VM wasn't actively used. Deleting the entire Resource Group stops all hidden disk/IP charges.
2. **Budget Alerts & Tags:** Created a monthly Budget Alert before provisioning, and tagged `autopulse-lab-rg` with `project=autopulse` and `auto_destroy=true`.
3. **Azure Policy & Region Capabilities:** Azure for Students restricts allowed regions, and newer regions (`indiasouthcentral`) didn't support ACR cloud builds—moving to `eastasia` solved region support.
4. **`TasksOperationsNotAllowed` on Student ACR:** Microsoft blocks `az acr build` on Student subscriptions. We solved this the real-world CI/CD way: **GitHub Actions** builds the images for free and pushes them to ACR using encrypted **GitHub Secrets** (`ACR_USERNAME`, `ACR_PASSWORD`).
5. **Saving Database Costs with Neon + Driver Match:** Instead of paying for Azure PostgreSQL Flexible Server, we used Neon's free tier, stored the connection string in an encrypted Container App **secret** (`secretref:database-url`), and used `postgresql+psycopg://` for our `psycopg` v3 driver.
6. **Health & Readiness:** Verified `GET /health/ready` returned `{"status":"healthy","service":"autopulse-api","environment":"azure-lab","checks":{"database":"up"},"detail":null}`, and learned how `App replicas are not ready` points directly to startup logs (`az containerapp logs show`).

---

## 5. Weaknesses in Module 1 (What Future Modules Will Cure)

| Weakness in v1 | Cured In |
|---|---|
| Slow webhooks freeze API threads ("Frozen Waiter"); multiple subscribers run sequentially | **Module 7** (Message broker queue + background workers) |
| Timeouts (`504`) + retries can trigger duplicate webhook deliveries | **Module 7** (`Idempotency-Key` + DB unique constraint) |
| No automatic retries, rate limits, circuit breakers, or Dead-Letter Queue | **Module 7** (Backoff + jitter, rate limiter, circuit breaker, DLQ) |
| Manual testing & `Base.metadata.create_all()` instead of safe schema migrations | **Module 2** (Pytest 4-layer suite + Alembic migrations) |
| ACR admin password stored in GitHub Secrets; manual `az` CLI commands | **Modules 3 & 4** (CI security scans, Terraform IaC, passwordless Azure OIDC) |
| No live metrics charts, distributed traces, or automated alerts | **Module 6** (Prometheus, Grafana, OpenTelemetry, KQL, bots) |

---

## 6. Clean Teardown Checklist (Keep Azure at ₹0)

Delete the temporary lab Resource Group in Cloud Shell when finished:
```bash
az group delete --name autopulse-lab-rg --yes --no-wait
```
Then check **Resource groups** in the Azure Portal (wait ~2–3 minutes and refresh) to confirm `autopulse-lab-rg` is completely gone.
