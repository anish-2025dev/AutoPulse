"""Expand phase: add optional nullable description column to rules.

Backward-compatible with v1 application revisions during rolling/canary deploys.

Revision ID: 0002_add_rule_description
Revises: 0001_initial_schema
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_add_rule_description"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("rules", sa.Column("description", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("rules", "description")
