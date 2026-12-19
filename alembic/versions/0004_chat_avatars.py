"""add chat avatar paths

Revision ID: 0004_chat_avatars
Revises: 0003_refresh_tokens
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_chat_avatars"
down_revision: Union[str, None] = "0003_refresh_tokens"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("chats", sa.Column("avatar_path", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("chats", "avatar_path")
