"""Add notifications table for in-app notifications.

Revision ID: 20261217_0001
Revises: 20261216_0003
Create Date: 2026-12-17

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20261217_0001'
down_revision = '20261216_0003'
branch_labels = None
depends_on = None


def upgrade():
    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.Enum(
            'REGISTRATION_COMPLETED', 'CLAIM_SUBMITTED', 'CLAIM_APPROVED', 'CLAIM_REJECTED',
            'CLAIM_DISPUTED', 'HANDOVER_CONFIRMED', 'MATCH_FOUND', 'REPORT_EXPIRING',
            'REPORT_EXPIRED', 'MESSAGE_RECEIVED',
            name='notificationtype'), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=True),
        sa.Column('report_id', sa.Integer(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, default=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['claims.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['report_id'], ['reports.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['user_profiles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    # Indexes for efficient querying
    op.create_index('ix_notifications_user_id', 'notifications', ['user_id'], unique=False)
    op.create_index('ix_notifications_user_read_created', 'notifications', ['user_id', 'is_read', 'created_at'], unique=False)
    op.create_index('ix_notifications_user_type', 'notifications', ['user_id', 'type'], unique=False)
    op.create_index('ix_notifications_claim_id', 'notifications', ['claim_id'], unique=False)
    op.create_index('ix_notifications_report_id', 'notifications', ['report_id'], unique=False)


def downgrade():
    # Drop indexes first
    op.drop_index('ix_notifications_report_id', table_name='notifications')
    op.drop_index('ix_notifications_claim_id', table_name='notifications')
    op.drop_index('ix_notifications_user_type', table_name='notifications')
    op.drop_index('ix_notifications_user_read_created', table_name='notifications')
    op.drop_index('ix_notifications_user_id', table_name='notifications')
    # Drop notifications table
    op.drop_table('notifications')
    # Drop enum type
    op.execute("DROP TYPE IF EXISTS notificationtype")