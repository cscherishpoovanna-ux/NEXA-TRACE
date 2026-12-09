"""add_registration_workflow_columns

Revision ID: add_registration_wf
Revises: a4f2c3b7e
Create Date: 2026-12-09 09:30:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'add_registration_wf'
down_revision = 'a4f2c3b7e'
branch_labels = None
depends_on = None


def upgrade():
    # Check if columns already exist (safety check)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [c['name'] for c in inspector.get_columns('user_profiles')]
    
    # Add registration_approved column if not exists
    if 'registration_approved' not in columns:
        op.add_column('user_profiles',
            sa.Column('registration_approved', sa.Boolean(), nullable=False, server_default=sa.text('FALSE'))
        )
    
    # Add registration_approved_by_id column if not exists
    if 'registration_approved_by_id' not in columns:
        op.add_column('user_profiles',
            sa.Column('registration_approved_by_id', sa.Integer(), nullable=True)
        )
    
    # Add registration_approved_at column if not exists
    if 'registration_approved_at' not in columns:
        op.add_column('user_profiles',
            sa.Column('registration_approved_at', sa.DateTime(timezone=True), nullable=True)
        )
    
    # Add registration_rejection_reason column if not exists
    if 'registration_rejection_reason' not in columns:
        op.add_column('user_profiles',
            sa.Column('registration_rejection_reason', sa.Text(), nullable=True)
        )
    
    # Add foreign key constraint if not exists
    op.create_foreign_key(
        'fk_user_profiles_registration_approved_by',
        'user_profiles',
        'user_profiles',
        ['registration_approved_by_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade():
    # Drop foreign key first
    op.drop_constraint('fk_user_profiles_registration_approved_by', 'user_profiles', type_='foreignkey')
    
    # Drop columns in reverse order
    op.drop_column('user_profiles', 'registration_rejection_reason')
    op.drop_column('user_profiles', 'registration_approved_at')
    op.drop_column('user_profiles', 'registration_approved_by_id')
    op.drop_column('user_profiles', 'registration_approved')
