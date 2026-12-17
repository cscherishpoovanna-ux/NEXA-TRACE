"""merge heads

Revision ID: c4022b206480
Revises: 20261214_0002, add_registration_wf
Create Date: 2026-12-16 06:47:19.202976

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c4022b206480'
down_revision = ('20261214_0002', 'add_registration_wf')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
