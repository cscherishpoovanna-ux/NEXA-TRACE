"""
backend/app/models/otp.py
One-Time Password model for Gmail OTP verification.
Stores hashed OTP with expiry and attempt tracking.
"""

import enum
from datetime import UTC, datetime

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin

_otp_hasher = PasswordHasher(time_cost=2, memory_cost=16384, parallelism=2, hash_len=32, salt_len=16)


def _as_utc(dt: datetime | None) -> datetime | None:
    """Normalize naive SQLite datetimes to UTC for safe comparison."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class OTPPurpose(str, enum.Enum):
    REGISTRATION = "REGISTRATION"
    PASSWORD_RESET = "PASSWORD_RESET"
    EMAIL_CHANGE = "EMAIL_CHANGE"


class OTP(db.Model, TimestampMixin):
    """
    One-Time Password for email verification.
    Stores Argon2id hash of OTP, not plaintext.
    Single-use, time-limited, with attempt tracking.
    """

    __tablename__ = "otps"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Reference to the user profile (can be null for pending registration)
    profile_id: Mapped[int | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True, index=True)

    # Email the OTP was sent to
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Hashed OTP
    otp_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Purpose of this OTP
    purpose: Mapped[OTPPurpose] = mapped_column(Enum(OTPPurpose), nullable=False, default=OTPPurpose.REGISTRATION)

    # Expiry & usage tracking
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Attempt tracking
    attempt_count: Mapped[int] = mapped_column(nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(nullable=False, default=5)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Rate limiting / resend cooldown
    resend_cooldown_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Pending registration payload (usn, department, display_name, password_hash)
    meta_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    profile: Mapped["UserProfile"] = relationship("UserProfile", foreign_keys=[profile_id])  # noqa: F821

    __table_args__ = (
        Index("ix_otps_email_purpose_active", "email", "purpose", "is_used"),
        Index("ix_otps_expires_at", "expires_at"),
    )

    @staticmethod
    def hash_otp(otp_code: str) -> str:
        """Hash a plaintext OTP code using Argon2id."""
        return _otp_hasher.hash(otp_code)

    @staticmethod
    def verify_otp(otp_hash: str, otp_code: str) -> bool:
        """Verify a plaintext OTP code against a stored hash."""
        try:
            return _otp_hasher.verify(otp_hash, otp_code)
        except (VerifyMismatchError, InvalidHashError):
            return False

    def is_expired(self) -> bool:
        """Check if OTP has expired."""
        expires = _as_utc(self.expires_at)
        return expires is not None and datetime.now(UTC) >= expires

    def is_valid(self) -> bool:
        """Check if OTP is valid for verification."""
        return not self.is_expired() and not self.is_used and self.attempt_count < self.max_attempts

    def can_resend(self) -> bool:
        """Check if resend cooldown has passed."""
        cooldown = _as_utc(self.resend_cooldown_until)
        if cooldown is None:
            return True
        return datetime.now(UTC) >= cooldown

    def __repr__(self) -> str:
        return f"<OTP id={self.id} email={self.email!r} purpose={self.purpose} used={self.is_used}>"
