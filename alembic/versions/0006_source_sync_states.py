"""cache source chat metadata between requests

Revision ID: 0006_source_sync_states
Revises: 0005_noise_patterns
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_source_sync_states"
down_revision: Union[str, None] = "0005_noise_patterns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "source_sync_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source"),
    )


def downgrade() -> None:
    op.drop_table("source_sync_states")
