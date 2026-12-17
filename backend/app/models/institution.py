"""
backend/app/models/institution.py
Stores institution-wide settings — never hardcoded values.
Only one active row at a time (enforced by is_active flag + application logic).
is_demo=True marks placeholder synthetic data.
"""

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app import db
from app.models.mixins import TimestampMixin


class InstitutionSettings(db.Model, TimestampMixin):
    """
    All institution-specific values live here, never hardcoded.
    Fields like name, address, USN pattern, departments list, logo URL.
    SMTP configuration for Gmail OTP delivery.
    """

    __tablename__ = "institution_settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(10), nullable=False, default="IN")
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # VTU/college-specific
    usn_pattern: Mapped[str | None] = mapped_column(
        String(100), nullable=True, comment="Regex pattern for validating USN"
    )
    affiliation: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Department configuration (JSON array of department names)
    departments: Mapped[str | None] = mapped_column(Text, nullable=True, comment="JSON array of department names")

    # SMTP Configuration for Gmail OTP delivery
    smtp_host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    smtp_port: Mapped[int | None] = mapped_column(nullable=True)
    smtp_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    smtp_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    smtp_use_tls: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    smtp_from_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    smtp_from_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Operational
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    @classmethod
    def get_settings(cls) -> "InstitutionSettings | None":
        """Return the active institution settings row, or the first row if none marked active."""
        return cls.query.filter_by(is_active=True).first() or cls.query.first()

    def __repr__(self) -> str:
        return f"<InstitutionSettings id={self.id} name={self.name!r}>"

