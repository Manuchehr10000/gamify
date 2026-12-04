"""polls and text after a task: «Сообщение после выполнения» on tasks, «Пояснение» on questions, and a poll's
questions have no right answer

Revision ID: 0021
Revises: 0020
"""
from alembic import op
import sqlalchemy as sa

revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('tasks', sa.Column('done_message', sa.Text(), nullable=False, server_default=''))
    op.add_column('questions', sa.Column('explanation', sa.Text(), nullable=False, server_default=''))
    op.alter_column('questions', 'correct', existing_type=sa.Integer(), nullable=True)


def downgrade() -> None:
    op.execute("DELETE FROM questions WHERE correct IS NULL")
    op.alter_column('questions', 'correct', existing_type=sa.Integer(), nullable=False)
    op.drop_column('questions', 'explanation')
    op.drop_column('tasks', 'done_message')
