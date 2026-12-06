# Module 2 Runbook — Testing Pyramid & Alembic Migrations

## Running All 4 Test Layers in the Cloud (No Laptop Required)
1. Open your GitHub repository → **Actions** tab.
2. Select **Module 2 Test Pyramid & Alembic Check** (`test-module2.yml`).
3. Click **Run workflow** → **Run workflow**.
4. Inspect each step in the log:
   - **Layer 1 (Unit):** `pytest -m unit -v`
   - **Alembic Roundtrip:** `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`
   - **Layer 2 (Integration):** `pytest -m integration -v` against real PostgreSQL 16 & Redis 7
   - **Layers 3 & 4 (Smoke + E2E):** `pytest -m "smoke or e2e" -v` against live `autopulse-api` & `mock-webhook`

---

## Running Alembic Against Neon DB (Optional Cloud Shell Lab)
```bash
read -s -p "Paste Neon URL: " RAW_DB_URL; echo
export DATABASE_URL="${RAW_DB_URL/#postgresql:\/\//postgresql+psycopg:\/\/}"
export AUTO_CREATE_TABLES=false

alembic current
alembic history
alembic upgrade head
```

---

## Module 2 Break-and-Fix Labs (Plain-English Summary)

1. **Lab 1 — Break Rule Matching:** Change `rule_matches_event` temporarily -> `pytest -m unit` catches it in milliseconds without booting Postgres.
2. **Lab 2 — Break DB Constraints:** Test duplicate rule names -> `pytest -m integration` proves PostgreSQL enforces unique constraints (`409 Conflict`).
3. **Lab 3 — Inject `500` in Mock Webhook:** `tests/e2e/test_full_webhook_flow.py` automatically flips `mock-webhook` to `error_500`, verifies `"failed"`, restores `"ok"`, and verifies replay succeeds.
4. **Lab 4 — Faulty Migration Recovery:** Inspect `alembic downgrade -1` in CI or Cloud Shell to verify rolling back one revision cleanly removes `rules.description` without harming existing rows.
