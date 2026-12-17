"""Final schema stabilization - mark current state as stable.

This migration documents that the database schema is now stable with:
- handovers table with correct token_hash VARCHAR(64)
- claims table with ownership_verification_answer column
- All related indexes and constraints in place

Revision ID: 20261216_0003
Revises: 20261216_0002
Create Date: 2026-12-16

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20261216_0003'
down_revision = '20261216_0002'
branch_labels = None
depends_on = None


def upgrade():
    """No changes needed - this is a no-op migration marking current state as stable."""
    pass


def downgrade():
    """No changes needed - this is a no-op migration."""
    pass