"""add adaptive noise patterns

Revision ID: 0005_noise_patterns
Revises: 0004_chat_avatars
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_noise_patterns"
down_revision: Union[str, None] = "0004_chat_avatars"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "noise_patterns",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("normalized_text", sa.String(length=255), nullable=False),
        sa.Column("pattern_type", sa.String(length=20), nullable=False),
        sa.Column("match_count", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("normalized_text"),
    )


def downgrade() -> None:
    op.drop_table("noise_patterns")
