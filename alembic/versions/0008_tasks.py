from alembic import op
import sqlalchemy as sa

revision = "0008_tasks"
down_revision = "0007_user_telegram_data"

def upgrade():
    op.add_column("messages",sa.Column("is_task",sa.Boolean(),nullable=True))
    op.add_column("messages",sa.Column("deadline_text",sa.String(4000),nullable=True))

def downgrade():
    with op.batch_alter_table("messages") as table:
        table.drop_column("deadline_text")
        table.drop_column("is_task")
