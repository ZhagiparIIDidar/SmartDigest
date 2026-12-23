from alembic import op
import sqlalchemy as sa

revision = '0010_tasks'
down_revision = '0009_summary'


def upgrade():
    op.create_table('task_states',
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('message_id', sa.Integer, sa.ForeignKey('messages.id'), primary_key=True),
        sa.Column('done', sa.Boolean, nullable=False),
        sa.Column('due', sa.Date),
        sa.Column('hidden', sa.Boolean, nullable=False))


def downgrade():
    op.drop_table('task_states')
