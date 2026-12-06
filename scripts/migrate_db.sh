#!/usr/bin/env bash
set -euo pipefail

echo "Running Alembic migrations (upgrade head)..."
alembic upgrade head
echo "Migrations complete. Current revision:"
alembic current
