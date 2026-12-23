"""scope telegram chats and sync cache to users

Revision ID: 0007_user_telegram_data
Revises: 0006_source_sync_states
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_user_telegram_data"
down_revision: Union[str, None] = "0006_source_sync_states"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("chats") as batch:
        batch.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_chats_owner_id", "users", ["owner_id"], ["id"])

    # 0006 created an unnamed unique constraint on source. Recreate this
    # small cache table so one source can have one row per Day News user.
    op.rename_table("source_sync_states", "source_sync_states_old")
    op.create_table(
        "source_sync_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_source_sync_states_user_id"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source", "user_id", name="uq_source_sync_states_source_user"),
    )
    op.execute(
        "INSERT INTO source_sync_states (id, source, user_id, last_synced_at) "
        "SELECT id, source, NULL, last_synced_at FROM source_sync_states_old"
    )
    op.drop_table("source_sync_states_old")


def downgrade() -> None:
    op.drop_table("source_sync_states")
    op.create_table(
        "source_sync_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source"),
    )
    with op.batch_alter_table("chats") as batch:
        batch.drop_constraint("fk_chats_owner_id", type_="foreignkey")
        batch.drop_column("owner_id")
