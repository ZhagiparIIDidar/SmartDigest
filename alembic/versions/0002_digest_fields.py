"""add digest and source tracking fields

Revision ID: 0002_digest_fields
Revises: 0001_initial
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_digest_fields"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column("refresh_interval_minutes", sa.Integer(), nullable=False, server_default="60"),
    )
    op.add_column("chats", sa.Column("source_chat_id", sa.String(length=255), nullable=True))
    op.add_column(
        "messages",
        sa.Column("source_message_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "messages",
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "uq_messages_source_message_id",
        "messages",
        ["source_message_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_messages_source_message_id", table_name="messages")
    op.drop_column("messages", "processed_at")
    op.drop_column("messages", "source_message_id")
    op.drop_column("chats", "source_chat_id")
    op.drop_column("profiles", "refresh_interval_minutes")
