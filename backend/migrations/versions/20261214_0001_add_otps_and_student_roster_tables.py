"""Add otps and student_roster tables for USN validation and Gmail OTP verification.

Revision ID: 20261214_0001
Revises: 20261211_0001
Create Date: 2026-12-14

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20261214_0001'
down_revision = '20261211_0001'
branch_labels = None
depends_on = None


def upgrade():
    # Create otps table
    op.create_table(
        'otps',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('profile_id', sa.Integer(), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('otp_hash', sa.String(length=255), nullable=False),
        sa.Column('purpose', sa.Enum('REGISTRATION', 'PASSWORD_RESET', 'EMAIL_CHANGE', name='otppurpose'), nullable=False, default='REGISTRATION'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=False, default=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('attempt_count', sa.Integer(), nullable=False, default=0),
        sa.Column('max_attempts', sa.Integer(), nullable=False, default=5),
        sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resend_cooldown_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('meta_data', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['profile_id'], ['user_profiles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_otps_email_purpose_active', 'otps', ['email', 'purpose', 'is_used'], unique=False)
    op.create_index('ix_otps_expires_at', 'otps', ['expires_at'], unique=False)
    op.create_index(op.f('ix_otps_profile_id'), 'otps', ['profile_id'], unique=False)

    # Create student_roster table
    op.create_table(
        'student_roster',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('usn', sa.String(length=20), nullable=False),
        sa.Column('full_name', sa.String(length=120), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('joining_year', sa.Integer(), nullable=True),
        sa.Column('expected_graduation_year', sa.Integer(), nullable=True),
        sa.Column('course_duration_years', sa.Integer(), nullable=False, default=4),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_graduated', sa.Boolean(), nullable=False, default=False),
        sa.Column('graduation_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('graduation_extension_authorized', sa.Boolean(), nullable=False, default=False),
        sa.Column('imported_by_id', sa.Integer(), nullable=True),
        sa.Column('imported_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('import_batch_id', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['imported_by_id'], ['user_profiles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('usn')
    )
    op.create_index('ix_student_roster_dept_active', 'student_roster', ['department', 'is_active'], unique=False)
    op.create_index('ix_student_roster_year_active', 'student_roster', ['joining_year', 'is_active'], unique=False)
    op.create_index(op.f('ix_student_roster_usn'), 'student_roster', ['usn'], unique=True)
    op.create_index(op.f('ix_student_roster_email'), 'student_roster', ['email'], unique=False)
    op.create_index(op.f('ix_student_roster_imported_by_id'), 'student_roster', ['imported_by_id'], unique=False)


def downgrade():
    # Drop student_roster table
    op.drop_index(op.f('ix_student_roster_imported_by_id'), table_name='student_roster')
    op.drop_index(op.f('ix_student_roster_email'), table_name='student_roster')
    op.drop_index(op.f('ix_student_roster_usn'), table_name='student_roster')
    op.drop_index('ix_student_roster_year_active', table_name='student_roster')
    op.drop_index('ix_student_roster_dept_active', table_name='student_roster')
    op.drop_table('student_roster')

    # Drop otps table
    op.drop_index(op.f('ix_otps_profile_id'), table_name='otps')
    op.drop_index('ix_otps_expires_at', table_name='otps')
    op.drop_index('ix_otps_email_purpose_active', table_name='otps')
    op.drop_table('otps')

    # Drop enum type
    op.execute("DROP TYPE IF EXISTS otppurpose")