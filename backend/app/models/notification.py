"""
backend/app/models/notification.py
Notification model for in-app notifications.
"""

import enum
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin


class NotificationType(str, enum.Enum):
    """Notification event types."""
    REGISTRATION_COMPLETED = "REGISTRATION_COMPLETED"
    CLAIM_SUBMITTED = "CLAIM_SUBMITTED"
    CLAIM_APPROVED = "CLAIM_APPROVED"
    CLAIM_REJECTED = "CLAIM_REJECTED"
    CLAIM_DISPUTED = "CLAIM_DISPUTED"
    HANDOVER_CONFIRMED = "HANDOVER_CONFIRMED"
    MATCH_FOUND = "MATCH_FOUND"
    REPORT_EXPIRING = "REPORT_EXPIRING"
    REPORT_EXPIRED = "REPORT_EXPIRED"
    MESSAGE_RECEIVED = "MESSAGE_RECEIVED"


class Notification(db.Model, TimestampMixin):
    """
    In-app notification for users.
    Links to a user profile and optionally to related entities (claim, report, etc.).
    """

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[NotificationType] = mapped_column(Enum(NotificationType), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    # Optional references to related entities
    claim_id: Mapped[int | None] = mapped_column(
        ForeignKey("claims.id", ondelete="SET NULL"), nullable=True, index=True
    )
    report_id: Mapped[int | None] = mapped_column(
        ForeignKey("reports.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Read status
    is_read: Mapped[bool] = mapped_column(default=False, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["UserProfile"] = relationship(  # noqa: F821
        "UserProfile", back_populates="notifications"
    )
    claim: Mapped["Claim | None"] = relationship(  # noqa: F821
        "Claim", foreign_keys=[claim_id]
    )
    report: Mapped["Report | None"] = relationship(  # noqa: F821
        "Report", foreign_keys=[report_id]
    )

    __table_args__ = (
        Index("ix_notifications_user_read_created", "user_id", "is_read", "created_at"),
        Index("ix_notifications_user_type", "user_id", "type"),
    )

    def __repr__(self) -> str:
        return f"<Notification id={self.id} user_id={self.user_id} type={self.type} read={self.is_read}>"