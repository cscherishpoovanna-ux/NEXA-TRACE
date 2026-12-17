"""
backend/app/models/user.py
User profile table (auth credentials live in a future auth_users table in Phase A).
"""

import enum

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class UserRole(str, enum.Enum):
    STUDENT = "STUDENT"
    STAFF = "STAFF"
    MODERATOR = "MODERATOR"
    ADMIN = "ADMIN"
    SUPERADMIN = "SUPERADMIN"


class UserProfile(db.Model, TimestampMixin, SoftDeleteMixin):
    """
    Stores public profile information for all system users.
    Authentication credentials (password hash, tokens) will live in
    auth_users (Phase A). This table is intentionally kept lean.
    is_demo=True marks synthetic placeholder rows; never real student data.
    """

    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False, default=UserRole.STUDENT)

    # Optional college-specific fields
    usn: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Registration approval workflow
    registration_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    registration_approved_by_id: Mapped[int | None] = mapped_column(db.ForeignKey("user_profiles.id"), nullable=True)
    registration_approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    registration_rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    reports: Mapped[list["Report"]] = relationship(  # noqa: F821
        "Report", back_populates="reporter", foreign_keys="Report.reporter_id"
    )
    claims: Mapped[list["Claim"]] = relationship(  # noqa: F821
        "Claim", back_populates="claimant", foreign_keys="Claim.claimant_id"
    )
    reviewed_claims: Mapped[list["Claim"]] = relationship(  # noqa: F821
        "Claim", back_populates="reviewer", foreign_keys="Claim.reviewer_id"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        "AuditLog", back_populates="actor"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="user"
    )

    __table_args__ = (
        Index("ix_user_profiles_role_active", "role", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<UserProfile id={self.id} email={self.email!r} role={self.role}>"