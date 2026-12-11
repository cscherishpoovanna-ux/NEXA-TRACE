"""
backend/app/models/auth.py
Authentication models: AuthUser with password hashing, MFA, sessions.
"""

import enum
import secrets
from datetime import UTC, datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask_login import UserMixin
from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin

# Argon2 password hasher with secure defaults
_ph = PasswordHasher(
    time_cost=2,        # Number of iterations
    memory_cost=102400, # Memory usage in KiB (100 MB)
    parallelism=8,      # Number of parallel threads
    hash_len=32,        # Hash length in bytes
    salt_len=16         # Salt length in bytes
)


class MFAStatus(enum.StrEnum):
    """Multi-factor authentication status for a user."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    ENFORCED = "enforced"


class AuthUser(UserMixin, db.Model, TimestampMixin):
    """
    Authentication user model.
    Stores credentials (password hash) and MFA settings.
    Links to UserProfile via one-to-one relationship.
    """

    __tablename__ = "auth_users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    # Password authentication
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    password_changed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(UTC)
    )
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    account_locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    # MFA support
    mfa_status: Mapped[MFAStatus] = mapped_column(
        Enum(
            MFAStatus,
            values_callable=lambda enum_values: [status.value for status in enum_values],
        ),
        nullable=False,
        default=MFAStatus.DISABLED,
    )
    mfa_secret: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Session/Token management
    current_session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    csrf_token: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Profile relationship
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile", backref="auth_user", lazy="joined"
    )

    __table_args__ = (
        Index("ix_auth_users_session_id", "current_session_id"),
        UniqueConstraint("profile_id", name="uq_auth_users_profile"),
    )

    def __repr__(self) -> str:
        return f"<AuthUser id={self.id} email={self.profile.email!r}>"

    def set_password(self, password: str) -> None:
        """Hash and set password using argon2id."""
        self.password_hash = _ph.hash(password)
        self.password_changed_at = datetime.now(UTC)

    def check_password(self, password: str) -> bool:
        """Verify password against stored hash using argon2id."""
        # Check if account is locked
        if self.account_locked_until:
            # Handle both timezone-aware and naive datetimes
            locked_until = self.account_locked_until
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if datetime.now(UTC) < locked_until:
                return False
        try:
            _ph.verify(self.password_hash, password)
            return True
        except VerifyMismatchError:
            return False

    def record_failed_login(self) -> None:
        """Record a failed login attempt, lock account if threshold exceeded."""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            # Lock for 15 minutes
            self.account_locked_until = datetime.now(UTC) + timedelta(minutes=15)

    def record_successful_login(self, ip_address: str) -> None:
        """Record a successful login, reset counters."""
        self.failed_login_attempts = 0
        self.account_locked_until = None
        self.last_login_at = datetime.now(UTC)
        self.last_login_ip = ip_address

    def generate_session(self) -> str:
        """Generate a new session ID and CSRF token."""
        self.current_session_id = secrets.token_urlsafe(32)
        self.csrf_token = secrets.token_urlsafe(32)
        return self.current_session_id

    def validate_session(self, session_id: str) -> bool:
        """Validate that the provided session ID matches the current one."""
        return self.current_session_id == session_id

    def invalidate_session(self) -> None:
        """Invalidate the current session."""
        self.current_session_id = None
        self.csrf_token = None

    def is_mfa_enabled(self) -> bool:
        """Check if MFA is enabled for this user."""
        return self.mfa_status in (MFAStatus.ENABLED, MFAStatus.ENFORCED)

    def is_admin(self) -> bool:
        """Check if user has admin or superadmin role."""
        from app.models.user import UserRole

        return self.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN)

    def can_access_role(self, required_role) -> bool:
        """Check if user can access a resource requiring a specific role."""
        from app.models.user import UserRole

        role_hierarchy = {
            UserRole.STUDENT: 1,
            UserRole.STAFF: 2,
            UserRole.MODERATOR: 3,
            UserRole.ADMIN: 4,
            UserRole.SUPERADMIN: 5,
        }
        # Handle both string and enum role input
        role_input = required_role
        if isinstance(required_role, str):
            try:
                role_input = UserRole(required_role)
            except ValueError:
                return False
        user_level = role_hierarchy.get(self.profile.role, 0)
        required_level = role_hierarchy.get(role_input, 0)
        return user_level >= required_level