"""initial schema

Revision ID: e001
Revises:
Create Date: 2026-12-21

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'e001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'calendar_events',
        sa.Column('event_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('start_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('event_id'),
    )
    op.create_index(op.f('ix_calendar_events_event_id'), 'calendar_events', ['event_id'])
    op.create_index(op.f('ix_calendar_events_user_id'), 'calendar_events', ['user_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_calendar_events_user_id'), table_name='calendar_events')
    op.drop_index(op.f('ix_calendar_events_event_id'), table_name='calendar_events')
    op.drop_table('calendar_events')
