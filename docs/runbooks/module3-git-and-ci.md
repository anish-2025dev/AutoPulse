# Module 3 Runbook — GitHub Governance, CI Security & Break-and-Fix Labs

## 1. Enable Branch Protection on GitHub (One-Time Setup)
1. Open your GitHub repository → **Settings → Rules → Rulesets** (or **Branches → Add branch protection rule**).
2. Target branch: `main`.
3. Enable:
   - **Require a pull request before merging**
   - **Require status checks to pass before merging** → select:
     - `Lint, Typecheck & Unit Tests`
     - `Alembic, Integration, Smoke & E2E Tests`
     - `Secrets, Container CVEs, IaC Scan & SBOM`
4. Save changes.

---

## 2. Module 3 Practical Labs

### Lab 1: Catch a Lint or Test Error on a Pull Request
1. Create a short branch (e.g., `git checkout -b lab3/lint-test`).
2. Add an unused import or break an assertion in `tests/unit/`.
3. Push the branch and open a Pull Request → watch Branch Protection block the Merge button until fixed!

### Lab 2: Test Gitleaks Secret Detection
1. On a test branch, commit a fake AWS/GitHub secret pattern (never a real key!) in a dummy file.
2. Push the branch → watch `Secret scan with Gitleaks` fail the CI job immediately.
3. Undo safely on your test branch or delete the test branch without merging.

### Lab 3: Inspect Trivy CVE & CycloneDX SBOM Artifacts
1. Open any completed run of **AutoPulse CI & DevSecOps Pipeline** (`ci.yml`) on GitHub Actions.
2. Scroll down to **Artifacts** → download `security-and-sbom-reports`.
3. Inspect `trivy-image-report.json` (vulnerabilities) and `sbom-autopulse-api.cdx.json` (full package ingredients list).

### Lab 4: Verify `infra-plan.yml` IaC Guardrails (Ready for Module 4)
Once Terraform files are added under `infra/` in Module 4, opening a PR with an open firewall rule (`0.0.0.0/0`) will be flagged automatically by Trivy Config & Checkov in `.github/workflows/infra-plan.yml`.
