"""Add handovers table for secure QR-based item handover.

Revision ID: 20261216_0001
Revises: c4022b206480
Create Date: 2026-12-16

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20261216_0001'
down_revision = 'c4022b206480'
branch_labels = None
depends_on = None


def upgrade():
    # Create handovers table
    op.create_table(
        'handovers',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'CONFIRMED', 'EXPIRED', 'FAILED', name='handoverstatus'), nullable=False, default='PENDING'),
        sa.Column('confirmed_by_id', sa.Integer(), nullable=True),
        sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('failed_attempts', sa.Integer(), nullable=False, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['claims.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['confirmed_by_id'], ['user_profiles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('claim_id')
    )
    # Indexes for efficient querying
    op.create_index('ix_handovers_claim_status', 'handovers', ['claim_id', 'status'], unique=False)
    op.create_index('ix_handovers_expires_at_status', 'handovers', ['expires_at', 'status'], unique=False)
    op.create_index(op.f('ix_handovers_claim_id'), 'handovers', ['claim_id'], unique=True)
    op.create_index(op.f('ix_handovers_confirmed_by_id'), 'handovers', ['confirmed_by_id'], unique=False)
    op.create_index('ix_handovers_status', 'handovers', ['status'], unique=False)
    op.create_index('ix_handovers_expires_at', 'handovers', ['expires_at'], unique=False)
    # Index for O(1) token lookup during confirmation
    op.create_index(op.f('ix_handovers_token_hash'), 'handovers', ['token_hash'], unique=True)


def downgrade():
    # Drop indexes first
    op.drop_index('ix_handovers_status', table_name='handovers')
    op.drop_index('ix_handovers_expires_at', table_name='handovers')
    op.drop_index(op.f('ix_handovers_confirmed_by_id'), table_name='handovers')
    op.drop_index(op.f('ix_handovers_claim_id'), table_name='handovers')
    op.drop_index('ix_handovers_expires_at_status', table_name='handovers')
    op.drop_index('ix_handovers_claim_status', table_name='handovers')
    # Drop handovers table
    op.drop_table('handovers')
    # Drop enum type
    op.execute("DROP TYPE IF EXISTS handoverstatus")