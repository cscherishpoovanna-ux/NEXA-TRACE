"""
backend/app/api/v1/reports.py
Reports API endpoints for LOST/FOUND items.
Supports CRUD, filtering, pagination, and status enums.
"""

import contextlib
import logging
import os
import uuid
from datetime import UTC, datetime

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user
from sqlalchemy import inspect as sqlalchemy_inspect
from werkzeug.utils import secure_filename

from app import db
from app.api.v1.auth import admin_required, csrf_protected, login_required_custom
from app.config import BASE_DIR
from app.models.audit import AuditLog
from app.models.category import Category
from app.models.location import Building, Location
from app.models.report import (
    ClaimStatus,
    Report,
    ReportImage,
    ReportPrivateDetails,
    ReportStatus,
    ReportStatusHistory,
    ReportType,
)
from app.models.user import UserProfile, UserRole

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
        "type": report.report_type.value,
        "reporter_id": report.reporter_id,
        "category_id": report.category_id,
        "location_id": report.location_id,
        "item_name": report.item_name,
        "title": report.item_name,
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
            "color": report.category.color,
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
            "phone": report.reporter.phone,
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
    return current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)


@reports_bp.post("/reports")
@login_required_custom
@csrf_protected
def create_report():
    """
    Create a new LOST or FOUND report.
    Supports both JSON and multipart/form-data (for file uploads).
    Requires authentication (STUDENT, STAFF, or higher).

    JSON body:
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

    Multipart form-data:
    - type: "LOST" | "FOUND"
    - title: string (required)
    - description: string
    - category_id: int
    - location_id: int
    - color: string
    - brand: string
    - serial_number: string
    - date_lost_found: ISO8601 date string
    - contact_preference: string (EMAIL, PHONE, IN_APP)
    - private_details: string (optional)
    - images: file[] (optional, image files)
    """
    upload_dir = current_app.config.get("UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
    os.makedirs(upload_dir, exist_ok=True)

    def save_uploaded_file(file):
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            return None, "Invalid image file type"
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(upload_dir, unique_name)
        file.save(file_path)
        return file_path, None

    files_data = []
    form = None
    data = None
    private_data_input = None
    item_name = None
    report_type = None
    category_id = None
    location_id = None

    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        uploaded_files = request.files.getlist("images")

        report_type_str = form.get("type") or form.get("report_type")
        if report_type_str not in ("LOST", "FOUND"):
            return jsonify({"message": "report_type must be 'LOST' or 'FOUND'"}), 400
        report_type = ReportType(report_type_str)

        item_name = form.get("title") or form.get("item_name")
        if not item_name or not item_name.strip():
            return jsonify({"message": "item_name is required"}), 400
        if len(item_name) > 255:
            return jsonify({"message": "item_name must be 255 characters or less"}), 400

        cat_id = form.get("category_id")
        if cat_id:
            category_id = int(cat_id)
            category = Category.query.get(category_id)
            if not category:
                return jsonify({"message": "Invalid category_id"}), 400
            if not category.is_active:
                return jsonify({"message": "Category is not active"}), 400

        loc_id = form.get("location_id")
        if loc_id:
            location_id = int(loc_id)
            location = Location.query.get(location_id)
            if not location:
                return jsonify({"message": "Invalid location_id"}), 400
            if not location.is_active:
                return jsonify({"message": "Location is not active"}), 400

        date_str = form.get("date_lost_found") or form.get("incident_date")
        incident_date = None
        if date_str:
            with contextlib.suppress(ValueError):
                incident_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))

        for i, file in enumerate(uploaded_files):
            if file and file.filename:
                file_path, err = save_uploaded_file(file)
                if file_path:
                    files_data.append({
                        "file_path": file_path,
                        "file_name": secure_filename(file.filename),
                        "mime_type": file.mimetype,
                        "file_size": file.content_length,
                        "order": i,
                    })

        private_data_input = {
            "identifying_marks": None,
            "secret_detail": form.get("private_details"),
            "contact_preference": form.get("contact_preference"),
        }

        report = Report(
            report_type=report_type,
            reporter_id=current_user.profile.id,
            category_id=category_id,
            location_id=location_id,
            item_name=item_name.strip(),
            description=form.get("description"),
            color=form.get("color"),
            brand=form.get("brand"),
            serial_number=form.get("serial_number"),
            incident_date=incident_date,
            status=ReportStatus.REPORTED,
        )
    else:
        data = request.get_json()
        if data is None:
            return jsonify({"message": "Request body must be JSON or multipart/form-data"}), 400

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

        incident_date = None
        if data.get("incident_date"):
            try:
                incident_date = datetime.fromisoformat(data["incident_date"].replace("Z", "+00:00"))
            except ValueError:
                return jsonify({"message": "Invalid incident_date format (use ISO8601)"}), 400

        for i, img_data in enumerate(data.get("images", [])):
            if isinstance(img_data, dict):
                file_path = img_data.get("file_path")
                file_name = img_data.get("file_name")
                if file_path and file_name:
                    files_data.append({
                        "file_path": file_path,
                        "file_name": file_name,
                        "mime_type": img_data.get("mime_type"),
                        "file_size": img_data.get("file_size"),
                        "order": i,
                    })

        private_data_input = data.get("private_details")

        report = Report(
            report_type=report_type,
            reporter_id=current_user.profile.id,
            category_id=category_id if category_id else None,
            location_id=location_id if location_id else None,
            item_name=item_name.strip(),
            description=data.get("description"),
            color=data.get("color"),
            brand=data.get("brand"),
            serial_number=data.get("serial_number"),
            incident_date=incident_date,
            status=ReportStatus.REPORTED,
        )

    db.session.add(report)
    db.session.flush()

    for fd in files_data:
        image = ReportImage(
            report_id=report.id,
            file_path=fd["file_path"],
            file_name=fd["file_name"],
            mime_type=fd.get("mime_type"),
            file_size=fd.get("file_size"),
            is_primary=(fd["order"] == 0),
            display_order=fd["order"],
        )
        db.session.add(image)

    if private_data_input and isinstance(private_data_input, dict):
        private_details = ReportPrivateDetails(
            report_id=report.id,
            identifying_marks=private_data_input.get("identifying_marks"),
            purchase_proof_path=private_data_input.get("purchase_proof_path"),
            secret_detail=private_data_input.get("secret_detail"),
            contact_preference=private_data_input.get("contact_preference"),
        )
        db.session.add(private_details)

    status_history = ReportStatusHistory(
        report_id=report.id,
        from_status=None,
        to_status=ReportStatus.REPORTED.value,
        changed_by_id=current_user.profile.id,
        reason="Report created",
    )
    db.session.add(status_history)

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

    # Mine filter - only show reports owned by current user
    mine = request.args.get("mine")
    if mine and mine.lower() == "true":
        query = query.filter(Report.reporter_id == current_user.profile.id)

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
        "report": _serialize_report(report, include_private=include_private)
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
    return current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)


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


# === Categories, Buildings, Locations endpoints ===

@reports_bp.get("/categories")
def get_categories():
    """
    Get all active categories.
    Returns id, name, slug, icon, color, and description for each category.
    No authentication required - used by frontend for report creation.
    """
    columns = {column["name"] for column in sqlalchemy_inspect(db.engine).get_columns("categories")}
    fields = ("id", "name", "slug", "icon", "color", "description")
    selected = [getattr(Category, field) for field in fields if field in columns]
    query = db.session.query(*selected)
    if "is_active" in columns:
        query = query.filter(Category.is_active.is_(True))
    if "display_order" in columns:
        query = query.order_by(Category.display_order, Category.name)
    else:
        query = query.order_by(Category.name)

    categories = []
    for row in query.all():
        values = row._mapping
        categories.append({
            "id": values["id"],
            "name": values["name"],
            "slug": values["slug"],
            "icon": values.get("icon"),
            "color": values.get("color"),
            "description": values.get("description"),
        })
    return jsonify(categories), 200


@reports_bp.get("/buildings")
def get_buildings():
    """
    Get all active buildings.
    Returns id, name, code, description, and color for each building.
    Used by frontend for location selection.
    """
    columns = {column["name"] for column in sqlalchemy_inspect(db.engine).get_columns("buildings")}
    fields = ("id", "name", "code", "description", "color")
    selected = [getattr(Building, field) for field in fields if field in columns]
    query = db.session.query(*selected)
    if "is_active" in columns:
        query = query.filter(Building.is_active.is_(True))

    buildings = []
    for row in query.order_by(Building.name).all():
        values = row._mapping
        buildings.append({
            "id": values["id"],
            "name": values["name"],
            "code": values.get("code"),
            "description": values.get("description"),
            "color": values.get("color"),
        })
    return jsonify(buildings), 200


@reports_bp.get("/locations")
def get_locations():
    """
    Get all active locations with their building info.
    Returns id, name, building info, floor, and color for each location.
    Used by frontend for report creation.
    """
    location_columns = {
        column["name"] for column in sqlalchemy_inspect(db.engine).get_columns("locations")
    }
    building_columns = {
        column["name"] for column in sqlalchemy_inspect(db.engine).get_columns("buildings")
    }
    location_fields = ("id", "name", "building_id", "floor", "color")
    building_fields = ("id", "name", "code", "color")
    selected = [
        getattr(Location, field).label(f"location_{field}")
        for field in location_fields
        if field in location_columns
    ]
    selected.extend(
        getattr(Building, field).label(f"building_{field}")
        for field in building_fields
        if field in building_columns
    )
    query = db.session.query(*selected).outerjoin(
        Building, Location.building_id == Building.id
    )
    if "is_active" in location_columns:
        query = query.filter(Location.is_active.is_(True))
    if "is_active" in building_columns:
        query = query.filter(
            (Building.is_active.is_(True)) | (Building.id.is_(None))
        )

    locations = []
    for row in query.order_by(Location.name).all():
        values = row._mapping
        building = None
        if values.get("location_building_id") is not None:
            building = {
                "id": values.get("building_id"),
                "name": values.get("building_name"),
                "code": values.get("building_code"),
                "color": values.get("building_color"),
            }
        locations.append({
            "id": values["location_id"],
            "name": values["location_name"],
            "building": building,
            "floor": values.get("location_floor"),
            "color": values.get("location_color"),
        })
    return jsonify(locations), 200


# === Report edit endpoint ===

@reports_bp.patch("/reports/<int:report_id>")
@login_required_custom
@csrf_protected
def update_report(report_id: int):
    """
    Update a report's details (owner can edit their own, admins/moderators can edit any).
    Body JSON:
    {
        "item_name": string,
        "description": string,
        "category_id": int,
        "location_id": int,
        "color": string,
        "brand": string,
        "serial_number": string,
        "expiry_date": ISO8601 datetime string,
        "private_details": {identifying_marks, secret_detail, contact_preference}
    }
    Only fields that exist are updated (partial update).
    """
    report = Report.query.filter(
        Report.id == report_id,
        Report.deleted_at.is_(None)
    ).first()

    if not report:
        return jsonify({"message": "Report not found"}), 404

    # Check authorization: owner OR admin/moderator/superadmin
    if report.reporter_id != current_user.profile.id:
        if current_user.profile.role not in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR):
            return jsonify({"message": "Not authorized to edit this report"}), 403

    data = request.get_json()
    if data is None:
        return jsonify({"message": "Request body must be JSON"}), 400

    # Validate and update fields
    if "item_name" in data:
        item_name = data.get("item_name")
        if not item_name or not item_name.strip():
            return jsonify({"message": "item_name cannot be empty"}), 400
        if len(item_name) > 255:
            return jsonify({"message": "item_name must be 255 characters or less"}), 400
        report.item_name = item_name.strip()

    if "description" in data:
        report.description = data.get("description")

    if "category_id" in data:
        cat_id = data.get("category_id")
        if cat_id is not None:
            category = Category.query.get(cat_id)
            if not category:
                return jsonify({"message": "Invalid category_id"}), 400
            if not category.is_active:
                return jsonify({"message": "Category is not active"}), 400
            report.category_id = cat_id

    if "location_id" in data:
        loc_id = data.get("location_id")
        if loc_id is not None:
            location = Location.query.get(loc_id)
            if not location:
                return jsonify({"message": "Invalid location_id"}), 400
            if not location.is_active:
                return jsonify({"message": "Location is not active"}), 400
            report.location_id = loc_id

    if "color" in data:
        report.color = data.get("color")

    if "brand" in data:
        report.brand = data.get("brand")

    if "serial_number" in data:
        report.serial_number = data.get("serial_number")

    if "expiry_date" in data and data["expiry_date"] is not None:
        try:
            report.expiry_date = datetime.fromisoformat(data["expiry_date"].replace("Z", "+00:00"))
        except ValueError:
            return jsonify({"message": "Invalid expiry_date format (use ISO8601)"}), 400

    # Handle private details update
    if "private_details" in data and data["private_details"]:
        pd_data = data.get("private_details")
        if report.private_details:
            pd = report.private_details
        else:
            pd = ReportPrivateDetails(report_id=report.id)
            db.session.add(pd)

        pd.identifying_marks = pd_data.get("identifying_marks")
        pd.secret_detail = pd_data.get("secret_detail")
        pd.contact_preference = pd_data.get("contact_preference")
        # Note: purchase_proof_path not updatable via this endpoint

    db.session.commit()

    logger.info(f"Report {report_id} updated by {current_user.profile.email}")

    return jsonify({
        "message": "Report updated successfully",
        "report": _serialize_report(report, include_private=_can_view_private_details(report)),
    }), 200


# === Matches endpoints ===

from app.models.matching import MatchingConfigVersion, ReportMatch


@reports_bp.get("/matches")
@login_required_custom
def get_matches():
    """
    Get paginated list of existing matches.
    Query parameters:
    - page: page number (default 1)
    - per_page: items per page (default 10, max 50)
    - min_score: filter by minimum score (0-100)
    - match_type: filter by match_type (RULE_BASED, NLP, HYBRID)
    - search: text search on lost item name/description
    - sort_by: created_at or total_score (default total_score)
    - sort_order: asc or desc (default desc)
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 10, type=int), 50)
    min_score = request.args.get("min_score", type=float)
    request.args.get("match_type")
    search = request.args.get("search")
    sort_by = request.args.get("sort_by", "total_score")
    sort_order = request.args.get("sort_order", "desc")

    query = ReportMatch.query

    if min_score is not None:
        query = query.filter(ReportMatch.total_score >= min_score)

    if search:
        search_term = f"%{search.lower()}%"
        query = query.join(Report).filter(
            db.or_(
                Report.item_name.ilike(search_term),
                Report.description.ilike(search_term),
            )
        )

    if sort_by == "created_at":
        if sort_order == "asc":
            query = query.order_by(ReportMatch.created_at.asc())
        else:
            query = query.order_by(ReportMatch.created_at.desc())
    else:
        if sort_order == "asc":
            query = query.order_by(ReportMatch.total_score.asc())
        else:
            query = query.order_by(ReportMatch.total_score.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    matches = pagination.items

    matches_data = []
    for match in matches:
        lost_report = match.lost_report
        found_report = match.found_report

        lost_category = lost_report.category if lost_report else None
        lost_location = lost_report.location if lost_report else None
        lost_building = lost_location.building if lost_location else None
        lost_reporter = lost_report.reporter if lost_report else None
        lost_images = [{"url": img.file_path} for img in (lost_report.images if lost_report else [])]

        found_category = found_report.category if found_report else None
        found_location = found_report.location if found_report else False
        found_building = found_location.building if found_location else None
        found_reporter = found_report.reporter if found_report else None
        found_images = [{"url": img.file_path} for img in (found_report.images if found_report else [])]

        matches_data.append({
            "id": match.id,
            "score": round(match.total_score, 2),
            "match_type": getattr(match.config_version, 'version_name', None) if match.config_version else None,
            "created_at": match.created_at.isoformat() if match.created_at else None,
            "lost_report": {
                "id": lost_report.id if lost_report else None,
                "title": lost_report.item_name if lost_report else None,
                "description": lost_report.description if lost_report else None,
                "category": {
                    "name": lost_category.name,
                    "color": lost_category.color,
                } if lost_category else {"name": "Unknown", "color": "#64748b"},
                "location": {
                    "name": lost_location.name,
                    "building": {
                        "name": lost_building.name,
                    } if lost_building else None,
                } if lost_location else None,
                "images": lost_images,
                "reporter": {
                    "id": lost_reporter.id if lost_reporter else None,
                    "display_name": lost_reporter.display_name if lost_reporter else None,
                    "email": lost_reporter.email if lost_reporter else None,
                } if lost_reporter else None,
            },
            "found_report": {
                "id": found_report.id if found_report else None,
                "title": found_report.item_name if found_report else None,
                "description": found_report.description if found_report else None,
                "category": {
                    "name": found_category.name,
                    "color": found_category.color,
                } if found_category else {"name": "Unknown", "color": "#64748b"},
                "location": {
                    "name": found_location.name,
                    "building": {
                        "name": found_building.name,
                    } if found_building else None,
                } if found_location else None,
                "images": found_images,
                "reporter": {
                    "id": found_reporter.id if found_reporter else None,
                    "display_name": found_reporter.display_name if found_reporter else None,
                    "email": found_reporter.email if found_reporter else None,
                } if found_reporter else None,
            },
        })

    return jsonify({
        "matches": matches_data,
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
        "total_pages": pagination.pages,
    }), 200


# === Matching endpoints ===



@reports_bp.get("/matching")
@login_required_custom
def get_matching_config():
    """
    Get the current matching configuration.
    Returns weights and thresholds for report matching.
    """
    config = MatchingConfigVersion.query.order_by(MatchingConfigVersion.version_name.desc()).first()
    if not config:
        return jsonify({"active_config": None}), 200

    return jsonify({
        "active_config": {
            "version": config.version_name,
            "weights": {
                "name": config.weight_name,
                "description": config.weight_description,
                "category": config.weight_category,
                "location": config.weight_location,
                "color": config.weight_color,
                "brand": config.weight_brand,
            },
            "thresholds": {
                "auto_approve": config.threshold_auto_approve,
                "review": config.threshold_review,
                "hidden": config.threshold_hidden,
            }
        }
    }), 200


@reports_bp.post("/matching/run/<int:report_id>")
@login_required_custom
def run_matching_for_report(report_id: int):
    """
    Run matching for a specific FOUND report to find potential lost reports.
    Requires ADMIN or STAFF role.
    Returns list of matches found.
    """
    if current_user.profile.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.SUPERADMIN):
        return jsonify({"message": "Not authorized. ADMIN or STAFF role required."}), 403

    from app.api.v1.auth import _run_matching_for_report

    found_report = Report.query.filter(
        Report.id == report_id,
        Report.report_type == ReportType.FOUND,
        Report.deleted_at.is_(None)
    ).first()

    if not found_report:
        return jsonify({"message": "Found report not found or not a FOUND report"}), 404

    result, status = _run_matching_for_report(found_report.id)

    matches = result.get("matches", [])
    return jsonify({
        "found_report_id": found_report.id,
        "matches_count": len(matches),
        "matches": [{
            "lost_report_id": m.get("lost_report_id"),
            "found_report_id": m.get("found_report_id"),
            "total_score": m.get("total_score"),
            "score": m.get("score"),
            "band": m.get("band"),
            "matching_attributes": m.get("matching_attributes"),
            "conflicting_attributes": m.get("conflicting_attributes"),
            "score_name": m.get("scores", {}).get("name"),
            "score_description": m.get("scores", {}).get("description"),
            "score_category": m.get("scores", {}).get("category"),
            "score_location": m.get("scores", {}).get("location"),
            "match_type": None,
        } for m in matches],
        "config_version": result.get("config_version"),
        "disclaimer": result.get("disclaimer"),
    }), status


@reports_bp.post("/matching/run")
@login_required_custom
def run_matching_all():
    """
    Run matching for all FOUND reports that don't have matches yet.
    Requires ADMIN or STAFF role.
    Returns list of matches found across all reports.
    """
    if current_user.profile.role not in (UserRole.ADMIN, UserRole.STAFF, UserRole.SUPERADMIN):
        return jsonify({"message": "Not authorized. ADMIN or STAFF role required."}), 403

    from app.api.v1.auth import _run_matching_for_report

    found_reports = Report.query.filter(
        Report.report_type == ReportType.FOUND,
        Report.deleted_at.is_(None)
    ).all()

    all_matches = []
    for found_report in found_reports:
        result, status = _run_matching_for_report(found_report.id)
        matches = result.get("matches", [])
        all_matches.extend(matches)

    return jsonify({
        "message": "Matching completed for all FOUND reports",
        "matches_count": len(all_matches),
        "matches": [{
            "lost_report_id": m.get("lost_report_id"),
            "found_report_id": m.get("found_report_id"),
            "total_score": m.get("total_score"),
            "score": m.get("score"),
            "band": m.get("band"),
            "matching_attributes": m.get("matching_attributes"),
            "conflicting_attributes": m.get("conflicting_attributes"),
            "score_name": m.get("scores", {}).get("name"),
            "score_description": m.get("scores", {}).get("description"),
            "score_category": m.get("scores", {}).get("category"),
            "score_location": m.get("scores", {}).get("location"),
            "match_type": None,
        } for m in all_matches],
        "disclaimer": "AI-generated matches are suggestions only and do not establish ownership.",
    }), 200


@reports_bp.get("/admin/stats")
@admin_required
def get_admin_stats():
    """
    Get system-wide statistics for Admin panel.
    Requires ADMIN or SUPERADMIN role.
    Returns aggregated metrics for the admin dashboard.
    """
    total_users = UserProfile.query.count()
    pending_registrations = UserProfile.query.filter_by(registration_approved=False).count()

    # Get report stats for admin view
    all_reports = Report.query.filter(Report.deleted_at.is_(None)).all()
    my_reports = [
        report for report in all_reports
        if report.reporter_id == current_user.profile.id
    ]

    stats = {
        "totalUsers": total_users,
        "pendingRegistrations": pending_registrations,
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
