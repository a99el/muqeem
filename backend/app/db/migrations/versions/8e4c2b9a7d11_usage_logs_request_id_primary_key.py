"""use request_id as usage log primary key

Revision ID: 8e4c2b9a7d11
Revises: 1f529bd14219
Create Date: 2026-05-04 14:15:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8e4c2b9a7d11"
down_revision: str | Sequence[str] | None = "1f529bd14219"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Keep usage_logs to the exact zero-retention metadata contract."""
    op.drop_index("ix_usage_logs_request_id", table_name="usage_logs")
    op.drop_constraint("usage_logs_pkey", "usage_logs", type_="primary")
    op.drop_column("usage_logs", "id")
    op.create_primary_key("usage_logs_pkey", "usage_logs", ["request_id"])


def downgrade() -> None:
    """Restore the former surrogate key for downgrade compatibility."""
    op.drop_constraint("usage_logs_pkey", "usage_logs", type_="primary")
    op.add_column("usage_logs", sa.Column("id", sa.UUID(), nullable=True))
    op.execute("UPDATE usage_logs SET id = gen_random_uuid() WHERE id IS NULL")
    op.alter_column("usage_logs", "id", nullable=False)
    op.create_primary_key("usage_logs_pkey", "usage_logs", ["id"])
    op.create_index("ix_usage_logs_request_id", "usage_logs", ["request_id"], unique=False)
