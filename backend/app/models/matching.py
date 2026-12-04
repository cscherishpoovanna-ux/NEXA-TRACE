"""
backend/app/models/matching.py
Matching configuration versions and match suggestion results.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin


class MatchingConfigVersion(db.Model, TimestampMixin):
    """
    Versioned matching weights and thresholds.
    Default weights: name=25, desc=25, category=15, location=15, color=10, brand=10
    Default thresholds: auto_approve=85, review=65, hidden_below=40
    Only one row should be is_active=True at a time.
    is_demo=True marks the seed row.
    """

    __tablename__ = "matching_config_versions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    version_name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Scoring weights (must sum to 100)
    weight_name: Mapped[float] = mapped_column(Float, nullable=False, default=25.0)
    weight_description: Mapped[float] = mapped_column(Float, nullable=False, default=25.0)
    weight_category: Mapped[float] = mapped_column(Float, nullable=False, default=15.0)
    weight_location: Mapped[float] = mapped_column(Float, nullable=False, default=15.0)
    weight_color: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    weight_brand: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)

    # Decision thresholds (0-100)
    threshold_auto_approve: Mapped[float] = mapped_column(Float, nullable=False, default=85.0)
    threshold_review: Mapped[float] = mapped_column(Float, nullable=False, default=65.0)
    threshold_hidden: Mapped[float] = mapped_column(Float, nullable=False, default=40.0)

    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="SET NULL"), nullable=True
    )

    matches: Mapped[list["ReportMatch"]] = relationship(
        "ReportMatch", back_populates="config_version"
    )

    def __repr__(self) -> str:
        return f"<MatchingConfigVersion id={self.id} version={self.version_name!r} active={self.is_active}>"


class ReportMatch(db.Model, TimestampMixin):
    """
    A computed match suggestion between a LOST and a FOUND report.
    Score is 0-100; components are stored for transparency/debugging.
    """

    __tablename__ = "report_matches"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    lost_report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    found_report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    config_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("matching_config_versions.id", ondelete="RESTRICT"), nullable=True
    )

    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_name: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_description: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_category: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_location: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_color: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_brand: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    is_reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reviewed_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="RESTRICT"), nullable=True
    )

    lost_report: Mapped["Report"] = relationship(  # noqa: F821
        "Report", foreign_keys=[lost_report_id], back_populates="match_as_lost"
    )
    found_report: Mapped["Report"] = relationship(  # noqa: F821
        "Report", foreign_keys=[found_report_id], back_populates="match_as_found"
    )
    config_version: Mapped["MatchingConfigVersion"] = relationship(
        "MatchingConfigVersion", back_populates="matches"
    )

