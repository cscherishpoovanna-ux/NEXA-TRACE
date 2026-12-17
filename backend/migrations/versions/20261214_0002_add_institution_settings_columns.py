"""Add departments and SMTP columns to institution_settings.

Revision ID: 20261214_0002
Revises: 20261214_0001
Create Date: 2026-12-14

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20261214_0002'
down_revision = '20261214_0001'
branch_labels = None
depends_on = None


def upgrade():
    # Add departments column (JSON array of department names)
    op.add_column('institution_settings',
        sa.Column('departments', sa.Text(), nullable=True,
                  comment="JSON array of department names"))

    # Add SMTP configuration columns for Gmail OTP delivery
    op.add_column('institution_settings',
        sa.Column('smtp_host', sa.String(length=255), nullable=True))

    op.add_column('institution_settings',
        sa.Column('smtp_port', sa.Integer(), nullable=True))

    op.add_column('institution_settings',
        sa.Column('smtp_username', sa.String(length=255), nullable=True))

    op.add_column('institution_settings',
        sa.Column('smtp_password', sa.String(255), nullable=True))

    op.add_column('institution_settings',
        sa.Column('smtp_use_tls', sa.Boolean(), nullable=False, server_default='1'))

    op.add_column('institution_settings',
        sa.Column('smtp_from_email', sa.String(length=255), nullable=True))

    op.add_column('institution_settings',
        sa.Column('smtp_from_name', sa.String(length=100), nullable=True))


def downgrade():
    # Remove SMTP columns first
    op.drop_column('institution_settings', 'smtp_from_name')
    op.drop_column('institution_settings', 'smtp_from_email')
    op.drop_column('institution_settings', 'smtp_use_tls')
    op.drop_column('institution_settings', 'smtp_password')
    op.drop_column('institution_settings', 'smtp_username')
    op.drop_column('institution_settings', 'smtp_port')
    op.drop_column('institution_settings', 'smtp_host')

    # Remove departments column
    op.drop_column('institution_settings', 'departments')