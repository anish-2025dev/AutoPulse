# ADR 0003: DevSecOps CI Pipeline, Supply-Chain Scanning & Branch Governance

- **Status:** Accepted
- **Date:** 2026-12-06
- **Module:** Module 3

## Context
Manual workflow triggers cannot prevent broken code, type errors, leaked secrets, or vulnerable container images from reaching `main`. Additionally, infrastructure changes must be validated without exposing credentials or state to untrusted pull requests.

## Decision
1. Enforce automated quality and testing gates on every push/PR to `main` via `.github/workflows/ci.yml`:
   - `ruff check .` and `mypy app bots tests`
   - Unit, Alembic migration, PostgreSQL/Redis integration, Smoke, and 7-partner E2E tests
2. Add supply-chain security gates on every build:
   - Full-history secret scanning with **Gitleaks**
   - Filesystem, Dockerfile config, and container image CVE scanning with **Trivy**
   - Dockerfile policy checks with **Checkov**
   - **CycloneDX SBOM** generation uploaded as a workflow artifact alongside the Trivy CVE JSON report
3. Add `.github/workflows/infra-plan.yml` for Terraform formatting, validation, and IaC security scanning while explicitly blocking untrusted fork PRs from privileged plan contexts.
4. Enable `.github/CODEOWNERS` and `.github/dependabot.yml` for automated dependency alerts and review ownership.

## Consequences
- **Positive:** Secrets, broken migrations, lint/type issues, and known `HIGH`/`CRITICAL` vulnerabilities are caught automatically before deployment.
- **Tradeoff:** Pull requests wait ~2–3 minutes for full CI + container security scans before merging.
