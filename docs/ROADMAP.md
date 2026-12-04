# AutoPulse
## Complete DevOps, Azure Cloud, CI/CD, Automation & System Design Learning Roadmap

**Project:** AutoPulse — Fault-Tolerant Event, Webhook & Automation Engine  
**Primary Language:** Python 3.12  
**Backend Framework:** FastAPI  
**Reverse Proxy / Gateway:** Nginx (local) + Container Apps Ingress / APIM concepts (Azure)  
**Cloud Platform:** Microsoft Azure (Azure for Students cost-safe design)  
**Container Orchestration:** Docker Compose, Azure Container Apps, Local Kubernetes (`kind` + Helm)  
**Infrastructure as Code:** Terraform  
**CI/CD:** GitHub Actions  
**Testing:** Pytest (Unit, Integration, E2E, Smoke, Contract, Load)  
**Monitoring & Tracing:** Prometheus, Grafana, OpenTelemetry, Azure Monitor, Log Analytics (KQL)  
**Development Environments:** Cross-platform — Windows 11 (Docker Desktop + WSL2/PowerShell) and Ubuntu Linux  
**Repository:** GitHub

---

## 1. Project Vision

AutoPulse is not primarily an application development project. It is an engineering laboratory designed to build deep, transferable, production-grade mastery of **DevOps, Cloud Engineering, Testing, Automation, Deployment, Observability, SRE, and System Design**.

The application itself remains intentionally small (~5% of total effort). Its job is to provide a realistic distributed system where we provision cloud infrastructure, build CI/CD pipelines, generate realistic traffic and failures, observe behavior live, and engineer real fixes.

### The Industry Problem AutoPulse Solves
Modern systems depend on third-party APIs, payment gateways, notification services, and internal microservices:
- Events arrive in bursts (orders, payments, monitoring alerts, CI triggers).
- Calling downstream webhooks synchronously inside API requests ties up worker threads.
- If a downstream service slows down or goes offline, API latency spikes, requests time out, retries trigger duplicate actions, and cascading failures take down the system.

AutoPulse solves this by decoupling event ingestion from downstream execution using reliable queues, background workers, idempotency, rate limiting, circuit breakers, dead-letter queues, and automated recovery.

We start with an **intentionally naive, synchronous v1** so we can measure a real baseline, break it with bots, and prove every improvement with hard metrics.

---

## 2. Learning Priorities & Time Split

| Area | Target Effort |
|---|---:|
| DevOps, Linux, Docker, Kubernetes & Operations | 20% |
| Azure Cloud & Terraform (IaC) | 20% |
| System Design, Chaos & Reliability Labs | 15% |
| Testing & Quality Engineering | 12% |
| Git, GitHub & CI/CD Security Pipelines | 12% |
| Automation & Scripting (App, Ops & Cloud) | 8% |
| Observability, SRE & Incident Response | 8% |
| Main Application Code (FastAPI) | 5% |

---

## 3. How Every Topic Will Be Taught

Every major topic follows this strict 7-step loop:
1. **Fundamentals:** What it is, why it exists, how it works under the hood, and how it fails.
2. **Real Industry Usage:** How teams use it in production, tradeoffs, alternatives, and when *not* to use it.
3. **Interview Preparation:** 5–10 realistic scenario, architecture, and troubleshooting Q&As.
4. **Hands-On Implementation:** Build it ourselves cleanly.
5. **Verification:** Prove it works via commands, tests, logs, traces, metrics, or cloud CLI inspection.
6. **Break-and-Fix:** Intentionally break it, diagnose root cause, and recover.
7. **Documentation:** Record Architecture Decision Records (`docs/adr/`), runbooks (`docs/runbooks/`), and postmortems (`docs/postmortems/`).

---

## 4. Complete Module Roadmap

### MODULE 1 — Linux Foundations, Reverse Proxy, Naive App v1 & Docker

**Objective:** Run a minimal synchronous FastAPI app behind an Nginx reverse proxy alongside PostgreSQL, Redis (unused in v1), and a flaky mock webhook target using production-style Docker containers.

#### 1.1 Linux & Shell Engineering
- Navigation & file ops: `pwd`, `ls`, `cd`, `mkdir`, `rm`, `cp`, `mv`, `cat`, `less`, `grep`, `find`, `jq`
- Permissions & ownership: `chmod`, `chown`, non-root UID/GID inside containers
- Process & signal lifecycle: `ps`, `top`/`htop`, `lsof`, `kill`, **graceful shutdown (`SIGTERM` vs `SIGKILL`)**
- Linux networking & debugging: `curl -v`, `ss -tulpn`, `dig`/`nslookup`, `nc -zv`, `df -h`, `du -sh`, `free -m`
- Environment variables, `.env` vs shell exports, exit codes (`$?`)

#### 1.2 Minimal Synchronous Application (v1)
- Endpoints: `POST /events`, `POST /rules`, `GET /rules`, `GET /jobs`, `POST /jobs/{id}/replay`, `GET /health`
- Concepts: HTTP request lifecycle, Pydantic validation, SQLAlchemy + PostgreSQL, 12-Factor config, structured JSON logs, synchronous webhook delivery.

#### 1.3 Mock Flaky Webhook Target
- Separate service simulating: `200 OK`, `500 Internal Server Error`, `429 Too Many Requests`, configurable `5s+` delays, timeouts, and connection drops.

#### 1.4 Nginx Reverse Proxy & Gateway Basics
- Place Nginx in front of FastAPI to learn reverse proxying, `X-Forwarded-For` / `X-Request-ID` headers, request timeouts (`504 Gateway Timeout` when v1 blocks), and TLS termination fundamentals.

#### 1.5 Production-Oriented Docker & Compose
- Multi-stage `Dockerfile` (builder vs slim runtime), non-root container user, `.dockerignore`, pinned dependencies, container `HEALTHCHECK`, resource limits.
- `docker-compose.yml`: `nginx`, `autopulse-api`, `postgres` (named volume), `redis` (provisioned early, unused in v1), `mock-webhook`.
- Service discovery via Docker DNS (`postgres:5432`, not `localhost`) and `depends_on` with `condition: service_healthy`.

#### Practical Labs (Module 1)
1. Hit `/events` with a `5s` slow webhook target and watch Nginx return `504 Gateway Timeout`.
2. Stop PostgreSQL and inspect `/health` and API behavior.
3. Restart containers and verify data persists in the named Postgres volume.
4. Inspect Docker networks, DNS resolution (`dig`/`nc`), and container logs.
5. Misconfigure DB credentials / hostname and debug from logs.
6. Verify the container runs as a non-root user (`id` inside container) and handles `SIGTERM` gracefully.

---

### MODULE 2 — Testing Engineering & Zero-Downtime Database Management

**Objective:** Establish high engineering confidence with a 4-layer test pyramid and safe database schema evolution.

#### 2.1 Four-Layer Testing Pyramid (Pytest)
1. **Unit Tests (`tests/unit/`):** Isolated business logic, rule matching, backoff math, parametrization, fixtures, monkeypatching/mocking, coverage reports.
2. **Integration Tests (`tests/integration/`):** Real PostgreSQL and Redis via Docker/Testcontainers — transactions, constraints, DB rollback/cleanup, connection pooling.
3. **End-to-End Tests (`tests/e2e/`):** Full stack (`Nginx -> API -> Postgres -> Mock Webhook`) verifying success, failure recording, and replay.
4. **Smoke Tests (`tests/smoke/`):** Fast post-deployment checks verifying `/health`, DB reachability, and critical endpoints.

#### 2.2 Database Engineering & Alembic Migrations
- Relational modeling, primary/foreign keys, indexes, ACID, isolation levels, connection pooling.
- **Alembic:** Migration versioning, `upgrade` / `downgrade`, rollback recovery.
- **Zero-Downtime Migrations (Expand-and-Contract pattern):** Why directly renaming or dropping columns breaks rolling/Canary deployments, and how to migrate safely in phases.
- **Contract, Negative, Boundary & Concurrency Tests.**

#### Practical Labs (Module 2)
1. Break a rule-matching condition and catch it with unit tests.
2. Break DB constraints/connectivity and inspect integration test failures.
3. Inject a 500 error in the mock webhook and verify E2E failure tracking.
4. Create a faulty Alembic migration, roll it back (`downgrade`), and recover cleanly.

---

### MODULE 3 — Git, GitHub Engineering & DevSecOps CI Pipelines

**Objective:** Automate code quality, testing, infrastructure validation, and supply-chain security on every pull request.

#### 3.1 Git & GitHub Engineering
- Git internals, branching strategies (trunk-based / GitHub Flow), interactive rebasing, cherry-picking, `reset` vs `revert`, conflict resolution, SemVer tags & releases.
- Branch protection rulesets, required status checks, `CODEOWNERS`, PR reviews, GitHub Environments & protection gates.

#### 3.2 GitHub Actions CI (`ci.yml` + `infra-plan.yml`)
- Workflows, triggers, job dependencies, matrix testing, pip/Docker layer caching, artifacts, custom composite actions, reusable workflows.
- `ci.yml` pipeline: Checkout -> Ruff lint -> MyPy typecheck -> Unit tests -> Service containers (Postgres/Redis) + Integration tests -> E2E tests -> Docker build -> Security scans -> Upload coverage & reports.
- `infra-plan.yml`: Run `terraform fmt -check`, `terraform validate`, and `terraform plan` on PRs and post the plan diff as a PR comment.

#### 3.3 DevSecOps & Supply-Chain Security
- **Secret Scanning:** `Gitleaks` in CI to block leaked keys/tokens.
- **SCA & Container Scanning:** `Trivy` filesystem + Docker image CVE scans + `Dependabot`.
- **IaC Security Scanning:** `Checkov` or `Trivy config` scanning Terraform files for misconfigurations (public blobs, open NSGs, missing Key Vault controls) before `apply`.
- **Supply Chain:** Dependency pinning, **SBOM generation (`syft` / Trivy SBOM)**, and image signing concepts (`cosign`).

#### Practical Labs (Module 3)
1. Open a PR with a lint error or failing test and verify branch protection blocks merge.
2. Intentionally commit a fake secret pattern and watch Gitleaks catch it.
3. Introduce an insecure Terraform rule (e.g., `0.0.0.0/0` inbound) and watch Checkov/Trivy flag it.
4. Inspect generated SBOM and Trivy CVE reports in GitHub Actions artifacts.

---

### MODULE 4 — Azure Cloud Foundations, Identity & Terraform

**Objective:** Master core Azure architecture, zero-secret authentication, and remote-state Terraform without burning Student credits.

#### 4.1 Cloud & Governance Fundamentals
- IaaS vs PaaS vs SaaS vs Serverless; Regions, Availability Zones, Shared Responsibility Model.
- Subscriptions, Resource Groups, ARM, Resource Tags (`env`, `owner`, `auto_destroy`), Azure Policy, Resource Locks.
- **FinOps & Student Credit Protection:** Budgets, cost alerts, checking student quotas/eligible regions before provisioning.

#### 4.2 Terraform & Remote State
- Providers, resources, data sources, variables, outputs, locals, reusable modules, dependency graphs, drift detection.
- **Bootstrap (`infra/bootstrap/`):** Azure Storage Account (Blob) + versioning + state locking for team-safe Terraform remote state.

#### 4.3 Identity, Security & Registry
- **Microsoft Entra ID, RBAC & Managed Identities:** System-assigned vs user-assigned identities, least-privilege roles (no connection strings with static passwords).
- **GitHub Actions <-> Azure OIDC:** Passwordless federated credentials (zero long-lived Azure client secrets stored in GitHub).
- **Azure Key Vault:** RBAC authorization, secret storage, Managed Identity secret retrieval.
- **Azure Container Registry (ACR):** Immutable Git-SHA tagging, `AcrPull` RBAC role for Container Apps, retention policies.

#### Practical Labs (Module 4)
1. Provision Resource Group, Tags, and Azure Budget alert via Terraform.
2. Bootstrap Azure Blob remote state and verify state locking.
3. Configure GitHub OIDC trust and run an authenticated `az` / `terraform plan` from GitHub Actions with zero stored secrets.
4. Store a secret in Key Vault and verify an identity-denied error when RBAC is missing, then fix it.
5. Push a SHA-tagged Docker image to ACR from CI.

---

### MODULE 5A — Azure Production Infrastructure & Progressive CD

**Objective:** Deploy AutoPulse to Azure using production patterns while keeping Student-tier costs strictly controlled.

> **Azure for Students Cost-Safety Rule:**
> - Keep **only one active environment** deployed at a time (`dev` / `staging` / `prod` toggled via Terraform `.tfvars`), and run `cleanup-ephemeral.yml` / `terraform destroy` after lab sessions.
> - Use **Azure Service Bus Standard** (queues, topics, DLQ, duplicate detection) and **Azure Database for PostgreSQL Flexible Server (Burstable B1ms)**. Avoid Premium-only Private Endpoints on Service Bus/Redis continuously; practice **VNet + Private Endpoints + Private DNS** on **Key Vault, Blob Storage, and PostgreSQL**, then tear down after verifying!

#### 5A.1 Azure Networking
- CIDR, subnets, routing, NSGs, Private Endpoints, Private DNS Zones.
- Ingress / TLS & API Gateway concepts (Container Apps Ingress vs Application Gateway vs Azure API Management).

#### 5A.2 Azure Compute & Data Services
- Compute comparison: VMs vs App Service vs ACI vs AKS vs Container Apps vs Functions.
- **Azure Container Apps (ACA):** Environments, API + Worker apps, **Revisions**, external vs internal ingress, **Canary & Blue-Green traffic splitting**, **KEDA autoscaling**, scale-to-zero, instant revision rollback.
- **Azure PostgreSQL Flexible Server**, **Azure Storage Account (Blob)** (audit/payload archive + SAS vs Managed Identity), **Azure Service Bus** (Queues, Peek-Lock, Complete/Abandon, DLQ, Duplicate Detection), and **Redis** (local/ACA or Azure Cache lab).

#### 5A.3 Full Staging-to-Production CD Pipelines
- `cd-staging.yml`: Push SHA image to ACR -> run Alembic migration -> deploy Staging revision -> run `tests/smoke/`.
- `cd-prod.yml`: Manual GitHub Environment approval -> deploy new Prod revision at `10%` Canary traffic -> verify health/errors -> shift to `100%` (or **auto-rollback** on failure).
- `cleanup-ephemeral.yml`: Scheduled/manual teardown to protect Azure credits.

#### Practical Labs (Module 5A)
1. Break Private DNS / NSG rules intentionally and diagnose connection timeouts.
2. Deploy a broken revision to Staging and catch it with the automated smoke test gate.
3. Perform a Canary traffic split (`90/10`) in Container Apps and execute an automated rollback.
4. Test Service Bus peek-lock, message abandonment, and Dead-Letter Queue inspection.
5. Run `cleanup-ephemeral.yml` and verify zero lingering paid resources.

---

### MODULE 5B — Hands-On Kubernetes (`kind`) & Helm Lab ($0 Cost)

**Objective:** Build real, interview-ready Kubernetes hands-on experience locally without paying for AKS control-plane/node costs, then compare ACA vs AKS from experience.

#### 5B.1 Kubernetes Core Objects (Local `kind` / Docker Desktop K8s)
- Cluster architecture (Control Plane vs Worker Nodes, `kubelet`, `etcd`, API Server).
- Write real manifests for AutoPulse:
  - `Namespace`, `ConfigMap`, `Secret`
  - `Deployment` (API + Worker), `ReplicaSet`, rolling updates & rollbacks (`kubectl rollout undo`)
  - `Service` (`ClusterIP`), `Ingress` (NGINX Ingress Controller)
  - **Liveness, Readiness & Startup Probes** + Resource `requests` and `limits`
  - **HPA (Horizontal Pod Autoscaler)** scaling pods under CPU/load
- **Helm:** Package AutoPulse as a reusable Helm chart with `values-dev.yaml` / `values-prod.yaml`.

#### Practical Labs (Module 5B)
1. Deploy AutoPulse to `kind` with `helm install` and expose it via NGINX Ingress.
2. Intentionally break a Readiness Probe or image tag (`ImagePullBackOff` / `CrashLoopBackOff`) and debug with `kubectl describe` and `kubectl logs`.
3. Trigger HPA pod autoscaling using a load burst and watch pods scale up and down.
4. Perform a rolling upgrade and `kubectl rollout undo`.

---

### MODULE 6 — Observability, Feature Flags, Automation Bots & SRE GameDays

**Objective:** See inside the running system with logs, metrics, and distributed traces, wire cloud automation, and run real incident drills.

#### 6.1 Observability & Telemetry
- Logs vs Metrics vs Traces; Correlation/Trace IDs; SLIs, SLOs, SLAs, Error Budgets; RED & USE methods.
- **OpenTelemetry:** Instrument FastAPI, SQLAlchemy, and outbound HTTP calls across API -> Worker -> Mock Target.
- **Prometheus & Grafana (Local):** Counters, gauges, histograms (`http_request_duration_seconds`), PromQL, dashboards for RPS, p95/p99 latency, error rate, queue depth, retry count, DLQ size.
- **Azure Monitor, Application Insights & Log Analytics:** Diagnostic settings, **KQL queries** (latency spikes, 5xx errors, container restarts), Metric Alerts + Action Groups.

#### 6.2 Dynamic Configuration & Feature Flags
- **Azure App Configuration (or config flag):** Toggle `PROCESSING_MODE=sync | async` and rate-limit thresholds live without redeploying code.

#### 6.3 Task & Cloud Automation Bots
- **Uptime Watcher Bot:** Polls endpoints, detects outages, emits recovery/incident events.
- **Azure Functions (Timer Trigger):** Serverless cron bot running scheduled health summaries / cleanup (`Scheduled Reporter`).
- **Auto-Remediation Bot:** Receives Azure Monitor Action Group webhook alerts -> executes safe remediation (e.g., replays DLQ messages after target recovery or scales workers) -> logs audit trail.

#### 6.4 SRE GameDay & Incident Response
- Practice real incident flow: Alert fires -> Investigate via KQL + Grafana + OpenTelemetry trace -> Follow `docs/runbooks/` -> Remediate -> Write a **Blameless Postmortem** in `docs/postmortems/`.

---

### MODULE 7 — System Design, Chaos Engineering & Reliability Labs

**Objective:** Use load and chaos bots to break the baseline system live, observe degradation on dashboards, and engineer each reliability pattern one by one with verified Before/After benchmarks.

#### 7.1 Chaos & Load Bot Suite
- **Load Generator Bot (`locust` / `asyncio`):** Configurable RPS bursts + ramp-up.
- **Flaky Downstream Bot + Toxiproxy:** Injects `500`/`429`, latency spikes, jitter, TCP resets, and total blackouts.
- **Duplicate-Retry Storm Bot:** Fires concurrent duplicate events and replay storms.

#### 7.2 Break-and-Fix Labs (`Baseline -> Break -> Observe -> Fix -> Re-benchmark`)
1. **Lab 1 — Synchronous Bottleneck:** Slow webhook blocks API (`p95 > 5s`, `504` errors) -> **Fix:** Async Queue (Redis / Azure Service Bus) + Background Worker Pool (`202 Accepted` in milliseconds, load leveling, backpressure).
2. **Lab 2 — Duplicate Execution:** Retry storm runs the same webhook twice -> **Fix:** `Idempotency-Key` + Postgres unique constraint + Redis distributed lock.
3. **Lab 3 — Noisy Neighbor / Traffic Flood:** Aggressive bot starves normal users -> **Fix:** Redis **Sliding-Window / Token-Bucket Rate Limiter** returning `429 Retry-After`.
4. **Lab 4 — Database Read Overload:** Repeated rule lookups spike DB CPU -> **Fix:** **Redis Cache-Aside** with TTL, explicit invalidation on `POST/PUT /rules`, and stampede protection.
5. **Lab 5 — Downstream Outage & Retry Storm:** Dead webhook wastes worker capacity -> **Fix:** **Exponential Backoff + Full Jitter**, **Circuit Breaker** (Closed -> Open -> Half-Open), and **Dead-Letter Queue (DLQ)** + safe replay.
6. **Lab 6 — Worker Queue Saturation:** Single worker falls behind under burst -> **Fix:** **KEDA queue-depth autoscaling** (Azure Container Apps) / **HPA** (Kubernetes).

#### 7.3 Core System Design Deep Dives & Before/After Benchmarks
- Horizontal vs vertical scaling, stateless vs stateful services, DB read replicas/partitioning/sharding, CAP theorem, eventual consistency, **Transactional Outbox pattern**, bulkheads, graceful degradation.
- Produce reproducible benchmark reports in `docs/benchmark-reports/` comparing Baseline v1 vs Final Hardened v2 across Throughput, P50/P95/P99 Latency, Error Rate, Duplicate Rate, and Recovery Time (only real measured numbers).

---

## 5. Evolved Repository Structure

```text
AutoPulse/
├── app/
│   ├── api/
│   ├── core/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   ├── workers/
│   ├── config.py
│   ├── database.py
│   └── main.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── smoke/
├── bots/
│   ├── task_bots/
│   │   ├── uptime_watcher/
│   │   ├── auto_remediation/
│   │   └── scheduled_reporter/
│   └── chaos_bots/
│       ├── load_generator/
│       ├── flaky_webhook/
│       └── duplicate_retry_storm/
├── docker/
│   ├── Dockerfile.api
│   ├── Dockerfile.worker
│   ├── nginx.conf
│   ├── docker-compose.yml
│   └── docker-compose.observability.yml
├── k8s/                                # Module 5B: Local kind + Helm lab
│   ├── manifests/
│   └── helm/autopulse/
├── infra/                              # Module 4 & 5A: Terraform on Azure
│   ├── bootstrap/
│   ├── modules/
│   │   ├── networking/
│   │   ├── identity/
│   │   ├── security/
│   │   ├── data/
│   │   ├── messaging/
│   │   ├── compute/
│   │   └── observability/
│   └── environments/
│       ├── dev/
│       ├── staging/
│       └── prod/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── infra-plan.yml
│   │   ├── cd-staging.yml
│   │   ├── cd-prod.yml
│   │   ├── scheduled-chaos.yml
│   │   └── cleanup-ephemeral.yml
│   ├── actions/
│   └── dependabot.yml
├── monitoring/
│   ├── prometheus/
│   ├── grafana/
│   ├── alerts/
│   └── kql/
├── scripts/
│   ├── setup_oidc.sh
│   ├── migrate_db.sh
│   └── benchmark_report.py
├── docs/
│   ├── ROADMAP.md
│   ├── architecture.md
│   ├── adr/
│   ├── runbooks/
│   ├── postmortems/
│   └── benchmark-reports/
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

*(Directories are created incrementally as each module begins.)*

---

## 6. Ground Rules

1. Application code stays minimal (~5–25% max); DevOps, Cloud, Testing, Automation, and System Design remain the core focus.
2. Explain fundamentals, tradeoffs, and interview Q&As before writing code for any module.
3. Never expose or commit secrets, tokens, or `.env` files.
4. Never leave paid Azure resources running between sessions — verify budgets and destroy ephemeral labs.
5. Every module ends with hands-on verification, intentional break-and-fix labs, and updated documentation (ADRs / runbooks).
6. Never report benchmark numbers that were not actually measured.
7. Stop after each module and wait for explicit confirmation before advancing.
