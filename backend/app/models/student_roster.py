"""
backend/app/models/student_roster.py
Official college student roster for USN validation.
Stores verified student records imported by Super Admin.
"""

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin


class StudentRoster(db.Model, TimestampMixin):
    """
    Official student roster imported from college records.
    Used for validating student registration USN against authorized data.
    One row per verified student.
    """

    __tablename__ = "student_roster"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Core identity fields from college records
    usn: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    # Academic info
    joining_year: Mapped[int | None] = mapped_column(nullable=True)
    expected_graduation_year: Mapped[int | None] = mapped_column(nullable=True)
    course_duration_years: Mapped[int] = mapped_column(nullable=False, default=4)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_graduated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    graduation_date: Mapped[DateTime | None] = mapped_column(DateTime, nullable=True)
    graduation_extension_authorized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Import tracking
    imported_by_id: Mapped[int | None] = mapped_column(ForeignKey("user_profiles.id"), nullable=True)
    imported_at: Mapped[DateTime | None] = mapped_column(DateTime, nullable=True)
    import_batch_id: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Relationships
    imported_by: Mapped["UserProfile"] = relationship("UserProfile", foreign_keys=[imported_by_id])

    __table_args__ = (
        Index("ix_student_roster_dept_active", "department", "is_active"),
        Index("ix_student_roster_year_active", "joining_year", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<StudentRoster usn={self.usn!r} name={self.full_name!r} dept={self.department!r}>"