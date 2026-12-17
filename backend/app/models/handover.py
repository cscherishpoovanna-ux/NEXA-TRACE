"""
backend/app/models/handover.py
Handover model for secure QR-based item handover.
Single-use token with 24h expiry, stored as SHA-256 hash.
"""

import enum
import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin


def _as_utc(dt: datetime | None) -> datetime | None:
    """Normalize naive SQLite datetimes to UTC for safe comparison."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class HandoverStatus(str, enum.Enum):
    """Handover status lifecycle."""
    PENDING = "PENDING"          # Token generated, awaiting confirmation
    CONFIRMED = "CONFIRMED"      # Handover completed successfully
    EXPIRED = "EXPIRED"          # Token expired before use
    FAILED = "FAILED"            # Invalid token used


class Handover(db.Model, TimestampMixin):
    """
    Secure QR-based item handover.
    Generates a high-entropy single-use token, stores only the SHA-256 hash.
    Token expires after 24 hours.
    Lookup is done directly by token_hash for O(1) verification.
    """

    __tablename__ = "handovers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.id", ondelete="RESTRICT"), nullable=False, index=True, unique=True
    )
    # Hashed token (SHA-256, 64 hex chars)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True, unique=True)
    # Token expiry (24 hours from creation)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # Status tracking
    status: Mapped[HandoverStatus] = mapped_column(
        Enum(HandoverStatus), nullable=False, default=HandoverStatus.PENDING, index=True
    )
    # Who confirmed the handover
    confirmed_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="SET NULL"), nullable=True
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Failed attempt tracking
    failed_attempts: Mapped[int] = mapped_column(default=0, nullable=False)

    # Relationships
    claim: Mapped["Claim"] = relationship("Claim", foreign_keys=[claim_id])  # noqa: F821
    confirmed_by: Mapped["UserProfile | None"] = relationship(  # noqa: F821
        "UserProfile", foreign_keys=[confirmed_by_id]
    )

    __table_args__ = (
        Index("ix_handovers_claim_status", "claim_id", "status"),
        Index("ix_handovers_expires_at_status", "expires_at", "status"),
        Index("ix_handovers_confirmed_by_id", "confirmed_by_id"),
    )

    @staticmethod
    def generate_token() -> str:
        """Generate a high-entropy random token for QR code."""
        import secrets
        return secrets.token_urlsafe(32)  # 256 bits of entropy

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a token using SHA-256."""
        return hashlib.sha256(token.encode('utf-8')).hexdigest()

    @staticmethod
    def verify_token(token_hash: str, token: str) -> bool:
        """Verify a token against a stored hash."""
        return hashlib.sha256(token.encode('utf-8')).hexdigest() == token_hash

    def is_expired(self) -> bool:
        """Check if token has expired."""
        expires = _as_utc(self.expires_at)
        return expires is not None and datetime.now(UTC) >= expires

    def is_valid_for_confirmation(self) -> bool:
        """Check if token can be used for confirmation."""
        return (
            self.status == HandoverStatus.PENDING
            and not self.is_expired()
        )

    def __repr__(self) -> str:
        return f"<Handover id={self.id} claim_id={self.claim_id} status={self.status}>"