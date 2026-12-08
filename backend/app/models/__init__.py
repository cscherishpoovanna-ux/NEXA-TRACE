"""
backend/app/models/__init__.py
Convenience re-exports. Import all models here so Alembic can discover them.
"""

from app.models.audit import AuditLog
from app.models.auth import AuthUser, MFAStatus
from app.models.backup import Backup, BackupEvent
from app.models.category import Category
from app.models.incident import IncidentEvent, SecurityIncident
from app.models.institution import InstitutionSettings
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion, ReportMatch
from app.models.report import (
    Claim,
    Report,
    ReportImage,
    ReportPrivateDetails,
    ReportStatusHistory,
)
from app.models.user import UserProfile, UserRole

__all__ = [
    "AuthUser",
    "AuditLog",
    "Backup",
    "BackupEvent",
    "Building",
    "Category",
    "Claim",
    "IncidentEvent",
    "InstitutionSettings",
    "Location",
    "MatchingConfigVersion",
    "MFAStatus",
    "Report",
    "ReportImage",
    "ReportMatch",
    "ReportPrivateDetails",
    "ReportStatusHistory",
    "SecurityIncident",
    "UserRole",
    "UserProfile",
]
