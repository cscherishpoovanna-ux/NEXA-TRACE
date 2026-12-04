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

    # Operational
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    def __repr__(self) -> str:
        return f"<InstitutionSettings id={self.id} name={self.name!r}>"

