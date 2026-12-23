from alembic import op
import sqlalchemy as sa

revision = '0009_summary'
down_revision = '0008_tasks'


def upgrade():
    op.create_table('digest_summaries',
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('fingerprint', sa.String(64), nullable=False),
        sa.Column('content', sa.String(20000), nullable=False))


def downgrade():
    op.drop_table('digest_summaries')
