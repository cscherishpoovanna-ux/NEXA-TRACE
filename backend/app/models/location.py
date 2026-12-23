"""
backend/app/models/location.py
Buildings and locations within the campus.
All campus-specific data lives in DB (not hardcoded).
"""

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db
from app.models.mixins import TimestampMixin


class Building(db.Model, TimestampMixin):
    """A named building on campus. All names come from the database."""

    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    color: Mapped[str | None] = mapped_column(String(100), nullable=True)

    locations: Mapped[list["Location"]] = relationship(
        "Location", back_populates="building", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Building id={self.id} name={self.name!r}>"


class Location(db.Model, TimestampMixin):
    """A specific spot within a building (room, corridor, floor, etc.)."""

    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    floor: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    color: Mapped[str | None] = mapped_column(String(100), nullable=True)

    building: Mapped["Building"] = relationship("Building", back_populates="locations")
    reports: Mapped[list["Report"]] = relationship(  # noqa: F821
        "Report", back_populates="location"
    )

    def __repr__(self) -> str:
        return f"<Location id={self.id} name={self.name!r}>"
