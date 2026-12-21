"""add active session lock column for duplicate prevention

Revision ID: c002
Revises: c001
Create Date: 2026-12-21

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'c002'
down_revision: Union[str, None] = 'c001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE sessions "
        "ADD COLUMN _active_lock INT GENERATED ALWAYS AS "
        "(IF(status IN ('in_progress', 'paused'), user_id, NULL)) VIRTUAL"
    )
    op.create_unique_constraint('uq_one_active_session', 'sessions', ['_active_lock'])


def downgrade() -> None:
    op.drop_constraint('uq_one_active_session', 'sessions', type_='unique')
    op.drop_column('sessions', '_active_lock')
