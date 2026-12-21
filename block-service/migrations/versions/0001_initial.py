"""initial schema

Revision ID: f001
Revises:
Create Date: 2026-12-21

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'f001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'block_rules',
        sa.Column('rule_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('url_pattern', sa.String(253), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('rule_id'),
        sa.UniqueConstraint('user_id', 'url_pattern', name='uq_block_rules_user_pattern'),
    )
    op.create_index(op.f('ix_block_rules_rule_id'), 'block_rules', ['rule_id'])
    op.create_index(op.f('ix_block_rules_user_id'), 'block_rules', ['user_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_block_rules_user_id'), table_name='block_rules')
    op.drop_index(op.f('ix_block_rules_rule_id'), table_name='block_rules')
    op.drop_table('block_rules')
