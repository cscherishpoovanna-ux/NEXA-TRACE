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
from app.models.otp import OTP, OTPPurpose
from app.models.handover import Handover, HandoverStatus
from app.models.notification import Notification, NotificationType
from app.models.report import (
    Claim,
    Report,
    ReportImage,
    ReportPrivateDetails,
    ReportStatusHistory,
)
from app.models.student_roster import StudentRoster
from app.models.user import UserProfile, UserRole

__all__ = [
    "AuthUser",
    "AuditLog",
    "Backup",
    "BackupEvent",
    "Building",
    "Category",
    "Claim",
    "Handover",
    "HandoverStatus",
    "IncidentEvent",
    "Notification",
    "NotificationType",
    "InstitutionSettings",
    "Location",
    "MatchingConfigVersion",
    "MFAStatus",
    "OTP",
    "OTPPurpose",
    "Report",
    "ReportImage",
    "ReportMatch",
    "ReportPrivateDetails",
    "ReportStatusHistory",
    "SecurityIncident",
    "StudentRoster",
    "UserRole",
    "UserProfile",
]
