# ADR 0002: Four-Layer Test Pyramid & Expand-and-Contract Alembic Migrations

- **Status:** Accepted
- **Date:** 2026-12-06
- **Module:** Module 2

## Context
Module 1 relied on manual `curl`/Swagger testing and `Base.metadata.create_all()` at app startup. `create_all()` cannot alter existing database tables, provides no version history, and breaks rolling deployments when schema and code versions overlap.

## Decision
1. Adopt a **4-layer Pytest pyramid** (`tests/unit/`, `tests/integration/`, `tests/e2e/`, `tests/smoke/`) separated by Pytest markers.
2. Introduce **Alembic** (`alembic/`) reading `DATABASE_URL` dynamically from `app.config.get_settings()` (never hardcoding credentials in `alembic.ini`).
3. Add `AUTO_CREATE_TABLES` setting so production/CI environments disable `create_all()` and let Alembic own schema changes.
4. Follow the **Expand-and-Contract** pattern for schema changes (demonstrated in `0002_add_rule_description` by adding a nullable `description` column compatible with both old and new API code), recognizing that application rollback and database rollback are separate operations.
5. Provide `.github/workflows/test-module2.yml` so all 4 test layers and Alembic `upgrade`/`downgrade` checks run in the cloud against real PostgreSQL and Redis service containers.

## Consequences
- **Positive:** Fast unit feedback (<1s), real DB constraint verification, repeatable E2E/smoke validation, and safe schema evolution without downtime.
- **Tradeoff:** Adding a schema change now requires generating/maintaining a migration file alongside ORM model updates.
