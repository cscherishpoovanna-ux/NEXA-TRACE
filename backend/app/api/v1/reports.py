"""
backend/app/api/v1/reports.py
Reports API endpoints for LOST/FOUND items.
Supports CRUD, filtering, pagination, and status enums.
"""

import logging
from datetime import UTC, datetime
from typing import Optional

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app import db
from app.models.audit import AuditLog
from app.models.category import Category
from app.models.location import Building, Location
from app.models.report import (
    Claim,
    ClaimStatus,
    Report,
    ReportImage,
    ReportPrivateDetails,
    ReportStatus,
    ReportStatusHistory,
    ReportType,
)
from app.models.user import UserProfile, UserRole
from app.api.v1.auth import admin_required, csrf_protected, login_required_custom

logger = logging.getLogger(__name__)

# Valid status transitions: from_status -> set of allowed to_status
# This enforces a strict lifecycle; any transition not in this table returns 400
VALID_STATUS_TRANSITIONS: dict[ReportStatus, set[ReportStatus]] = {
    ReportStatus.REPORTED: {ReportStatus.ACTIVE, ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.ACTIVE: {
        ReportStatus.CLAIM_REQUESTED,
        ReportStatus.ARCHIVED,
        ReportStatus.EXPIRED,
        ReportStatus.RETURNED,  # Owner can mark their LOST item as returned if found
    },
    ReportStatus.CLAIM_REQUESTED: {ReportStatus.UNDER_VERIFICATION, ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.UNDER_VERIFICATION: {ReportStatus.APPROVED, ReportStatus.REJECTED, ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.APPROVED: {ReportStatus.RETURNED, ReportStatus.DISPUTED, ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.RETURNED: {ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.REJECTED: {ReportStatus.DISPUTED, ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.DISPUTED: {ReportStatus.ARCHIVED, ReportStatus.EXPIRED},
    ReportStatus.EXPIRED: {ReportStatus.ARCHIVED},
    ReportStatus.ARCHIVED: set(),  # Terminal state - no transitions allowed
}

# Create blueprint for reports routes
reports_bp = Blueprint("reports", __name__)


def _serialize_report(report: Report, include_private: bool = False) -> dict:
    """Serialize a Report object to a dict for JSON response."""
    data = {
        "id": report.id,
        "report_type": report.report_type.value,
        "reporter_id": report.reporter_id,
        "category_id": report.category_id,
        "location_id": report.location_id,
        "item_name": report.item_name,
        "description": report.description,
        "color": report.color,
        "brand": report.brand,
        "serial_number": report.serial_number,
        "incident_date": report.incident_date.isoformat() if report.incident_date else None,
        "expiry_date": report.expiry_date.isoformat() if report.expiry_date else None,
        "status": report.status.value,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "updated_at": report.updated_at.isoformat() if report.updated_at else None,
        "deleted_at": report.deleted_at.isoformat() if report.deleted_at else None,
    }

    # Include related objects if loaded
    if report.category:
        data["category"] = {
            "id": report.category.id,
            "name": report.category.name,
            "slug": report.category.slug,
            "icon": report.category.icon,
        }
    if report.location:
        data["location"] = {
            "id": report.location.id,
            "name": report.location.name,
            "floor": report.location.floor,
            "building": {
                "id": report.location.building.id,
                "name": report.location.building.name,
                "code": report.location.building.code,
            } if report.location.building else None,
        }
    if report.reporter:
        data["reporter"] = {
            "id": report.reporter.id,
            "display_name": report.reporter.display_name,
            "email": report.reporter.email,
        }

    # Include images
    if report.images:
        data["images"] = [
            {
                "id": img.id,
                "file_path": img.file_path,
                "file_name": img.file_name,
                "mime_type": img.mime_type,
                "file_size": img.file_size,
                "is_primary": img.is_primary,
                "display_order": img.display_order,
            }
            for img in sorted(report.images, key=lambda x: x.display_order)
        ]

    # Include status history
    if report.status_history:
        data["status_history"] = [
            {
                "id": hist.id,
                "from_status": hist.from_status,
                "to_status": hist.to_status,
                "changed_by_id": hist.changed_by_id,
                "reason": hist.reason,
                "changed_at": hist.changed_at.isoformat() if hist.changed_at else None,
            }
            for hist in sorted(report.status_history, key=lambda x: x.changed_at)
        ]

    # Include private details only if authorized
    if include_private and report.private_details:
        pd = report.private_details
        data["private_details"] = {
            "identifying_marks": pd.identifying_marks,
            "purchase_proof_path": pd.purchase_proof_path,
            "secret_detail": pd.secret_detail,
            "contact_preference": pd.contact_preference,
        }

    # Include claims
    if report.claims:
        data["claims"] = [
            {
                "id": claim.id,
                "claimant_id": claim.claimant_id,
                "status": claim.status.value,
                "claim_note": claim.claim_note,
                "reviewer_id": claim.reviewer_id,
                "reviewer_note": claim.reviewer_note,
                "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
                "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
                "created_at": claim.created_at.isoformat() if claim.created_at else None,
            }
            for claim in report.claims
        ]

    return data


def _can_view_private_details(report: Report) -> bool:
    """Check if current user can view private details of a report."""
    if not current_user or not current_user.is_authenticated:
        return False
    # Reporter can view their own private details
    if report.reporter_id == current_user.profile.id:
        return True
    # Admins can view all private details
    if current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR):
        return True
    return False


@reports_bp.post("/reports")
@login_required_custom
@csrf_protected
def create_report():
    """
    Create a new LOST or FOUND report.
    Requires authentication (STUDENT, STAFF, or higher).
    Body JSON:
    {
        "report_type": "LOST" | "FOUND",
        "category_id": int,
        "location_id": int (optional),
        "item_name": string (required, max 255),
        "description": string (optional),
        "color": string (optional, max 100),
        "brand": string (optional, max 100),
        "serial_number": string (optional, max 100),
        "incident_date": ISO8601 datetime string (optional),
        "expiry_date": ISO8601 datetime string (optional),
        "images": array of {file_path, file_name, mime_type, file_size, is_primary, display_order} (optional),
        "private_details": {identifying_marks, purchase_proof_path, secret_detail, contact_preference} (optional)
    }
    """
    data = request.get_json()
    if data is None:
        return jsonify({"message": "Request body must be JSON"}), 400

    # Validate required fields
    report_type_str = data.get("report_type")
    if report_type_str not in ("LOST", "FOUND"):
        return jsonify({"message": "report_type must be 'LOST' or 'FOUND'"}), 400
    report_type = ReportType(report_type_str)

    item_name = data.get("item_name")
    if not item_name or not item_name.strip():
        return jsonify({"message": "item_name is required"}), 400
    if len(item_name) > 255:
        return jsonify({"message": "item_name must be 255 characters or less"}), 400

    category_id = data.get("category_id")
    if category_id is not None:
        category = Category.query.get(category_id)
        if not category:
            return jsonify({"message": "Invalid category_id"}), 400
        if not category.is_active:
            return jsonify({"message": "Category is not active"}), 400

    location_id = data.get("location_id")
    if location_id is not None:
        location = Location.query.get(location_id)
        if not location:
            return jsonify({"message": "Invalid location_id"}), 400
        if not location.is_active:
            return jsonify({"message": "Location is not active"}), 400

    # Parse optional datetime fields
    incident_date = None
    if data.get("incident_date"):
        try:
            incident_date = datetime.fromisoformat(data["incident_date"].replace("Z", "+00:00"))
        except ValueError:
            return jsonify({"message": "Invalid incident_date format (use ISO8601)"}), 400

    expiry_date = None
    if data.get("expiry_date"):
        try:
            expiry_date = datetime.fromisoformat(data["expiry_date"].replace("Z", "+00:00"))
        except ValueError:
            return jsonify({"message": "Invalid expiry_date format (use ISO8601)"}), 400

    # Create the report
    report = Report(
        report_type=report_type,
        reporter_id=current_user.profile.id,
        category_id=category_id,
        location_id=location_id,
        item_name=item_name.strip(),
        description=data.get("description"),
        color=data.get("color"),
        brand=data.get("brand"),
        serial_number=data.get("serial_number"),
        incident_date=incident_date,
        expiry_date=expiry_date,
        status=ReportStatus.REPORTED,
    )

    db.session.add(report)
    db.session.flush()  # Get the report ID

    # Add images if provided
    images_data = data.get("images", [])
    for i, img_data in enumerate(images_data):
        if isinstance(img_data, dict):
            file_path = img_data.get("file_path")
            file_name = img_data.get("file_name")
            if not file_path or not file_name:
                continue
            image = ReportImage(
                report_id=report.id,
                file_path=file_path,
                file_name=file_name,
                mime_type=img_data.get("mime_type"),
                file_size=img_data.get("file_size"),
                is_primary=img_data.get("is_primary", False),
                display_order=img_data.get("display_order", i),
            )
            db.session.add(image)

    # Add private details if provided
    private_data = data.get("private_details")
    if private_data and isinstance(private_data, dict):
        private_details = ReportPrivateDetails(
            report_id=report.id,
            identifying_marks=private_data.get("identifying_marks"),
            purchase_proof_path=private_data.get("purchase_proof_path"),
            secret_detail=private_data.get("secret_detail"),
            contact_preference=private_data.get("contact_preference"),
        )
        db.session.add(private_details)

    # Create initial status history entry
    status_history = ReportStatusHistory(
        report_id=report.id,
        from_status=None,
        to_status=ReportStatus.REPORTED.value,
        changed_by_id=current_user.profile.id,
        reason="Report created",
    )
    db.session.add(status_history)

    # Create audit log
    audit_log = AuditLog(
        actor_id=current_user.profile.id,
        actor_email=current_user.profile.email,
        action="report_create",
        resource_type="report",
        resource_id=report.id,
        detail=f"Created {report_type.value} report: {item_name}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    db.session.commit()

    logger.info(f"Report created: {report.id} ({report_type.value}) by {current_user.profile.email}")

    # Return the created report
    return jsonify({
        "message": "Report created successfully",
        "report": _serialize_report(report, include_private=_can_view_private_details(report)),
    }), 201


@reports_bp.get("/reports")
@login_required_custom
def list_reports():
    """
    Get paginated, filterable list of reports.
    Query parameters:
    - page: page number (default 1)
    - per_page: items per page (default 20, max 50)
    - report_type: LOST | FOUND
    - status: REPORTED | ACTIVE | CLAIM_REQUESTED | UNDER_VERIFICATION | APPROVED | RETURNED | REJECTED | DISPUTED | EXPIRED | ARCHIVED
    - category_id: int
    - location_id: int
    - search: text search on item_name and description
    - sort: created_at | incident_date | status (default created_at)
    - order: asc | desc (default desc)
    """
    if request.args.get("stats") == "true":
        all_reports = Report.query.filter(Report.deleted_at.is_(None)).all()
        if current_user.profile.role in (UserRole.STUDENT, UserRole.STAFF):
            all_reports = [
                report for report in all_reports
                if report.reporter_id == current_user.profile.id
            ]

        my_reports = [
            report for report in all_reports
            if report.reporter_id == current_user.profile.id
        ]
        stats = {
            "totalReports": len(all_reports),
            "lostItems": sum(report.report_type == ReportType.LOST for report in all_reports),
            "foundItems": sum(report.report_type == ReportType.FOUND for report in all_reports),
            "matchedItems": sum(bool(report.match_as_lost or report.match_as_found) for report in all_reports),
            "claimedItems": sum(bool(report.claims) for report in all_reports),
            "pendingClaims": sum(
                claim.status == ClaimStatus.PENDING
                for report in all_reports
                for claim in report.claims
            ),
            "myReports": len(my_reports),
            "myClaims": sum(
                claim.claimant_id == current_user.profile.id
                for report in all_reports
                for claim in report.claims
            ),
        }
        return jsonify(stats), 200

    if request.args.get("activity") == "true":
        try:
            limit = min(int(request.args.get("limit", 5)), 20)
        except ValueError:
            limit = 5

        reports = Report.query.filter(
            Report.deleted_at.is_(None)
        ).order_by(Report.created_at.desc()).limit(limit).all()
        activity = [
            {
                "id": report.id,
                "type": "report_created",
                "title": f"{report.report_type.value.title()} report created",
                "description": report.item_name,
                "timestamp": report.created_at.isoformat(),
                "reportId": report.id,
            }
            for report in reports
        ]
        return jsonify(activity), 200

    # Pagination
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 20)), 50)  # Cap at 50
    except ValueError:
        return jsonify({"message": "Invalid page or per_page parameter"}), 400

    # Build query
    query = Report.query.filter(Report.deleted_at.is_(None))

    # Filters
    report_type = request.args.get("report_type")
    if report_type:
        if report_type not in ("LOST", "FOUND"):
            return jsonify({"message": "Invalid report_type"}), 400
        query = query.filter(Report.report_type == ReportType(report_type))

    status = request.args.get("status")
    if status:
        try:
            query = query.filter(Report.status == ReportStatus(status))
        except ValueError:
            return jsonify({"message": "Invalid status"}), 400

    category_id = request.args.get("category_id")
    if category_id:
        try:
            query = query.filter(Report.category_id == int(category_id))
        except ValueError:
            return jsonify({"message": "Invalid category_id"}), 400

    location_id = request.args.get("location_id")
    if location_id:
        try:
            query = query.filter(Report.location_id == int(location_id))
        except ValueError:
            return jsonify({"message": "Invalid location_id"}), 400

    search = request.args.get("search")
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            db.or_(
                Report.item_name.ilike(search_term),
                Report.description.ilike(search_term),
            )
        )

    # Sorting
    sort_field = request.args.get("sort", "created_at")
    sort_order = request.args.get("order", "desc")

    valid_sort_fields = {"created_at", "incident_date", "status", "item_name"}
    if sort_field not in valid_sort_fields:
        sort_field = "created_at"

    if sort_field == "created_at":
        order_col = Report.created_at
    elif sort_field == "incident_date":
        order_col = Report.incident_date
    elif sort_field == "status":
        order_col = Report.status
    else:
        order_col = Report.item_name

    if sort_order.lower() == "asc":
        query = query.order_by(order_col.asc())
    else:
        query = query.order_by(order_col.desc())

    # Execute pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    reports_data = [
        _serialize_report(report, include_private=_can_view_private_details(report))
        for report in pagination.items
    ]

    return jsonify({
        "reports": reports_data,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_pages": pagination.pages,
            "total_items": pagination.total,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    }), 200


@reports_bp.get("/reports/<int:report_id>")
@login_required_custom
def get_report(report_id: int):
    """
    Get a single report with full details.
    Includes private details if user is reporter or admin/moderator.
    """
    report = Report.query.filter(
        Report.id == report_id,
        Report.deleted_at.is_(None)
    ).first()

    if not report:
        return jsonify({"message": "Report not found"}), 404

    include_private = _can_view_private_details(report)

    return jsonify({
        "report": _serialize_report(report, include_private=include_private),
    }), 200


@reports_bp.get("/reports/types")
def get_report_types():
    """
    Get static enum values for ReportType and ReportStatus.
    No authentication required - used by frontend for dropdowns.
    """
    return jsonify({
        "report_types": [rt.value for rt in ReportType],
        "report_statuses": [rs.value for rs in ReportStatus],
        "claim_statuses": [cs.value for cs in ClaimStatus],
    }), 200


@reports_bp.get("/reports/stats")
@login_required_custom
def get_report_stats():
    reports = Report.query.filter(Report.deleted_at.is_(None)).all()
    if current_user.profile.role in (UserRole.STUDENT, UserRole.STAFF):
        reports = [
            report for report in reports
            if report.reporter_id == current_user.profile.id
        ]

    my_reports = [
        report for report in reports
        if report.reporter_id == current_user.profile.id
    ]
    return jsonify({
        "totalReports": len(reports),
        "lostItems": sum(report.report_type == ReportType.LOST for report in reports),
        "foundItems": sum(report.report_type == ReportType.FOUND for report in reports),
        "matchedItems": sum(bool(report.match_as_lost or report.match_as_found) for report in reports),
        "claimedItems": sum(bool(report.claims) for report in reports),
        "pendingClaims": sum(
            claim.status == ClaimStatus.PENDING
            for report in reports
            for claim in report.claims
        ),
        "myReports": len(my_reports),
        "myClaims": sum(
            claim.claimant_id == current_user.profile.id
            for report in reports
            for claim in report.claims
        ),
    }), 200


@reports_bp.get("/reports/activity")
@login_required_custom
def get_report_activity():
    try:
        limit = min(int(request.args.get("limit", 5)), 20)
    except ValueError:
        limit = 5

    reports = Report.query.filter(
        Report.deleted_at.is_(None)
    ).order_by(Report.created_at.desc()).limit(limit).all()
    activity = [
        {
            "id": report.id,
            "type": "report_created",
            "title": f"{report.report_type.value.title()} report created",
            "description": report.item_name,
            "timestamp": report.created_at.isoformat(),
            "reportId": report.id,
        }
        for report in reports
    ]
    return jsonify(activity), 200


# === Admin/Moderator endpoints for report management ===

def _can_change_report_status(report: Report) -> bool:
    """Check if current user can change the status of a report.

    Owner (reporter) OR admin/moderator/superadmin can change status.
    """
    if not current_user or not current_user.is_authenticated:
        return False
    # Reporter (owner) can change their own report status
    if report.reporter_id == current_user.profile.id:
        return True
    # Admins/moderators/superadmins can change any report status
    if current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR):
        return True
    return False


@reports_bp.post("/reports/<int:report_id>/status")
@login_required_custom
@csrf_protected
def update_report_status(report_id: int):
    """
    Update report status (owner OR admin/moderator/superadmin).
    Body JSON:
    {
        "status": "ACTIVE" | "CLAIM_REQUESTED" | "UNDER_VERIFICATION" | "APPROVED" | "RETURNED" | "REJECTED" | "DISPUTED" | "EXPIRED" | "ARCHIVED",
        "reason": string (optional)
    }
    Valid transitions are enforced via VALID_STATUS_TRANSITIONS table.
    Invalid transition returns 400.
    """
    report = Report.query.filter(
        Report.id == report_id,
        Report.deleted_at.is_(None)
    ).first()

    if not report:
        return jsonify({"message": "Report not found"}), 404

    # Check authorization: owner OR admin/moderator
    if not _can_change_report_status(report):
        return jsonify({"message": "Not authorized to change this report's status"}), 403

    data = request.get_json()
    if data is None:
        return jsonify({"message": "Request body must be JSON"}), 400

    new_status_str = data.get("status")
    if not new_status_str:
        return jsonify({"message": "status is required"}), 400

    try:
        new_status = ReportStatus(new_status_str)
    except ValueError:
        return jsonify({"message": f"Invalid status. Valid values: {[s.value for s in ReportStatus]}"}), 400

    old_status = report.status
    if old_status == new_status:
        return jsonify({"message": "Report already has this status"}), 400

    # Validate transition using the transition table
    allowed_targets = VALID_STATUS_TRANSITIONS.get(old_status, set())
    if new_status not in allowed_targets:
        return jsonify({
            "message": f"Invalid status transition from {old_status.value} to {new_status.value}. "
                       f"Allowed: {[s.value for s in allowed_targets]}"
        }), 400

    # Update status
    report.status = new_status

    # Create status history entry (always, on every change)
    status_history = ReportStatusHistory(
        report_id=report.id,
        from_status=old_status.value,
        to_status=new_status.value,
        changed_by_id=current_user.profile.id,
        reason=data.get("reason"),
    )
    db.session.add(status_history)

    # Create audit log
    audit_log = AuditLog(
        actor_id=current_user.profile.id,
        actor_email=current_user.profile.email,
        action="report_status_change",
        resource_type="report",
        resource_id=report.id,
        detail=f"Status changed from {old_status.value} to {new_status.value}: {data.get('reason', '')}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    db.session.commit()

    logger.info(f"Report {report.id} status changed: {old_status.value} -> {new_status.value} by {current_user.profile.email}")

    return jsonify({
        "message": "Report status updated",
        "report": _serialize_report(report, include_private=_can_view_private_details(report)),
    }), 200


@reports_bp.delete("/reports/<int:report_id>")
@admin_required
@csrf_protected
def delete_report(report_id: int):
    """
    Soft delete a report (admin/moderator only).
    """
    report = Report.query.filter(
        Report.id == report_id,
        Report.deleted_at.is_(None)
    ).first()

    if not report:
        return jsonify({"message": "Report not found"}), 404

    report.deleted_at = datetime.now(UTC)

    # Create audit log
    audit_log = AuditLog(
        actor_id=current_user.profile.id,
        actor_email=current_user.profile.email,
        action="report_delete",
        resource_type="report",
        resource_id=report.id,
        detail=f"Soft deleted {report.report_type.value} report: {report.item_name}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    db.session.commit()

    logger.info(f"Report {report.id} deleted by {current_user.profile.email}")

    return jsonify({
        "message": "Report deleted successfully",
    }), 200