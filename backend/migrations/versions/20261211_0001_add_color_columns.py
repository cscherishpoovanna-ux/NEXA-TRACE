"""Add color columns to categories, buildings, and locations.

Revision ID: 20261211_0001
Revises: b844846259b3
Create Date: 2026-12-11

"""
from alembic import op
import sqlalchemy as sa

revision = '20261211_0001'
down_revision = 'b844846259b3'
branch_labels = None
depends_on = None


def upgrade():
    # Add color to categories
    op.add_column('categories', sa.Column('color', sa.String(length=100), nullable=True))

    # Add color to buildings
    op.add_column('buildings', sa.Column('color', sa.String(length=100), nullable=True))

    # Add color to locations
    op.add_column('locations', sa.Column('color', sa.String(length=100), nullable=True))


def downgrade():
    # Remove color from locations
    op.drop_column('locations', 'color')

    # Remove color from buildings
    op.drop_column('buildings', 'color')

    # Remove color from categories
    op.drop_column('categories', 'color')