"""add unique constraint to friend_requests

Revision ID: b002
Revises: b001
Create Date: 2026-12-21

"""
from typing import Sequence, Union
from alembic import op

revision: str = 'b002'
down_revision: Union[str, None] = 'b001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        'uq_friend_requests',
        'friend_requests',
        ['requester_id', 'target_user_id'],
    )


def downgrade() -> None:
    op.drop_constraint('uq_friend_requests', 'friend_requests', type_='unique')
