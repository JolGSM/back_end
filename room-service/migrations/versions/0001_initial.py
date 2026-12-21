"""initial schema

Revision ID: d001
Revises:
Create Date: 2026-12-21

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'd001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'rooms',
        sa.Column('room_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('is_private', sa.Boolean(), nullable=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('participant_count', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('room_id'),
    )
    op.create_index(op.f('ix_rooms_room_id'), 'rooms', ['room_id'])
    op.create_index(op.f('ix_rooms_owner_id'), 'rooms', ['owner_id'])

    op.create_table(
        'messages',
        sa.Column('message_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('message_id'),
    )
    op.create_index(op.f('ix_messages_message_id'), 'messages', ['message_id'])
    op.create_index(op.f('ix_messages_room_id'), 'messages', ['room_id'])

    op.create_table(
        'room_invites',
        sa.Column('invite_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=False),
        sa.Column('inviter_id', sa.Integer(), nullable=False),
        sa.Column('invitee_id', sa.Integer(), nullable=False),
        sa.Column('inviter_nickname', sa.String(100), nullable=False),
        sa.Column('room_name', sa.String(100), nullable=False),
        sa.Column('status', sa.String(20), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('invite_id'),
    )
    op.create_index(op.f('ix_room_invites_invite_id'), 'room_invites', ['invite_id'])
    op.create_index(op.f('ix_room_invites_room_id'), 'room_invites', ['room_id'])
    op.create_index(op.f('ix_room_invites_invitee_id'), 'room_invites', ['invitee_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_room_invites_invitee_id'), table_name='room_invites')
    op.drop_index(op.f('ix_room_invites_room_id'), table_name='room_invites')
    op.drop_index(op.f('ix_room_invites_invite_id'), table_name='room_invites')
    op.drop_table('room_invites')
    op.drop_index(op.f('ix_messages_room_id'), table_name='messages')
    op.drop_index(op.f('ix_messages_message_id'), table_name='messages')
    op.drop_table('messages')
    op.drop_index(op.f('ix_rooms_owner_id'), table_name='rooms')
    op.drop_index(op.f('ix_rooms_room_id'), table_name='rooms')
    op.drop_table('rooms')
