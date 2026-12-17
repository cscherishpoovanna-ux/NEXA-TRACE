"""
backend/app/models/report.py
Consolidated LOST/FOUND report table plus supporting tables:
 - ReportImage (Phase B: normalized photo storage)
 - ReportPrivateDetails (sensitive verification info, separate table)
 - ReportStatusHistory (append-only status audit trail)
 - Claim (claim requests against reports)
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class ReportType(str, enum.Enum):
    LOST = "LOST"
    FOUND = "FOUND"


class ReportStatus(str, enum.Enum):
    """Full status lifecycle with valid transitions enforced by the service layer."""
    REPORTED = "REPORTED"
    ACTIVE = "ACTIVE"
    CLAIM_REQUESTED = "CLAIM_REQUESTED"
    UNDER_VERIFICATION = "UNDER_VERIFICATION"
    APPROVED = "APPROVED"
    RETURNED = "RETURNED"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"
    EXPIRED = "EXPIRED"
    ARCHIVED = "ARCHIVED"


class ClaimStatus(str, enum.Enum):
    PENDING = "PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"
    WITHDRAWN = "WITHDRAWN"


class Report(db.Model, TimestampMixin, SoftDeleteMixin):
    """
    Single unified table for LOST and FOUND reports.
    report_type discriminates between the two.
    FULLTEXT index on (item_name, description) must be added in migration SQL.
    """

    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_type_status_cat_created",
              "report_type", "status", "category_id", "created_at"),
        Index("ix_reports_location_status", "location_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    report_type: Mapped[ReportType] = mapped_column(Enum(ReportType), nullable=False, index=True)

    reporter_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id", ondelete="RESTRICT"), nullable=True, index=True
    )

    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(100), nullable=True)
    brand: Mapped[str | None] = mapped_column(String(100), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)

    incident_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expiry_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus), nullable=False, default=ReportStatus.REPORTED, index=True
    )

    # Relationships
    reporter: Mapped["UserProfile"] = relationship(  # noqa: F821
        "UserProfile", back_populates="reports", foreign_keys=[reporter_id]
    )
    category: Mapped["Category"] = relationship(  # noqa: F821
        "Category", back_populates="reports"
    )
    location: Mapped["Location"] = relationship(  # noqa: F821
        "Location", back_populates="reports"
    )
    images: Mapped[list["ReportImage"]] = relationship(
        "ReportImage", back_populates="report", cascade="all, delete-orphan"
    )
    private_details: Mapped["ReportPrivateDetails | None"] = relationship(
        "ReportPrivateDetails", back_populates="report", uselist=False, cascade="all, delete-orphan"
    )
    status_history: Mapped[list["ReportStatusHistory"]] = relationship(
        "ReportStatusHistory", back_populates="report", cascade="all, delete-orphan"
    )
    claims: Mapped[list["Claim"]] = relationship(
        "Claim", back_populates="report", cascade="all, delete-orphan"
    )
    match_as_lost: Mapped[list["ReportMatch"]] = relationship(  # noqa: F821
        "ReportMatch", foreign_keys="ReportMatch.lost_report_id", back_populates="lost_report"
    )
    match_as_found: Mapped[list["ReportMatch"]] = relationship(  # noqa: F821
        "ReportMatch", foreign_keys="ReportMatch.found_report_id", back_populates="found_report"
    )

    def __repr__(self) -> str:
        return f"<Report id={self.id} type={self.report_type} status={self.status}>"

    # Property aliases for API compatibility
    @property
    def title(self) -> str:
        """Alias for item_name for API compatibility."""
        return self.item_name

    @property
    def type(self) -> ReportType:
        """Alias for report_type for API compatibility."""
        return self.report_type


class ReportImage(db.Model, TimestampMixin):
    """Normalized storage for report photos."""

    __tablename__ = "report_images"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    display_order: Mapped[int] = mapped_column(nullable=False, default=0)

    report: Mapped["Report"] = relationship("Report", back_populates="images")


class ReportPrivateDetails(db.Model, TimestampMixin):
    """
    Sensitive verification details — separate table with restricted access.
    Only visible to admins and the original reporter during verification.
    """

    __tablename__ = "report_private_details"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    identifying_marks: Mapped[str | None] = mapped_column(Text, nullable=True)
    purchase_proof_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    secret_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_preference: Mapped[str | None] = mapped_column(String(100), nullable=True)

    report: Mapped["Report"] = relationship("Report", back_populates="private_details")


class ReportStatusHistory(db.Model):
    """
    Append-only audit trail of report status transitions.
    No UPDATE or DELETE code paths should touch this table.
    """

    __tablename__ = "report_status_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    to_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    report: Mapped["Report"] = relationship("Report", back_populates="status_history")


class Claim(db.Model, TimestampMixin):
    """A claim request by a user for a found item (or retrieval of a lost item)."""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    claimant_id: Mapped[int] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[ClaimStatus] = mapped_column(
        Enum(ClaimStatus), nullable=False, default=ClaimStatus.PENDING, index=True
    )
    claim_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    ownership_verification_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="RESTRICT"), nullable=True
    )
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    handover_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    report: Mapped["Report"] = relationship("Report", back_populates="claims")
    claimant: Mapped["UserProfile"] = relationship(  # noqa: F821
        "UserProfile", foreign_keys=[claimant_id], back_populates="claims"
    )
    reviewer: Mapped["UserProfile"] = relationship(  # noqa: F821
        "UserProfile", foreign_keys=[reviewer_id], back_populates="claims"
    )

