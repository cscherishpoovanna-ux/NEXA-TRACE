"""
backend/app/api/v1/claims.py
Claims API endpoints for filing and managing claims on LOST items.
"""

from datetime import UTC, datetime

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.api.v1.auth import csrf_protected, login_required_custom
from app.models.audit import AuditLog
from app.models.notification import NotificationType
from app.models.report import Claim, ClaimStatus, Report, ReportStatus, ReportType
from app.models.user import UserRole
from app.utils.notifications import notify

claims_bp = Blueprint("claims", __name__)


def _serialize_claim(claim: Claim) -> dict:
    """Serialize a Claim object to a dict for JSON response."""
    data = {
        "id": claim.id,
        "claimant_id": claim.claimant_id,
        "status": claim.status.value,
        "claim_note": claim.claim_note,
        "ownership_verification_answer": claim.ownership_verification_answer,
        "reviewer_id": claim.reviewer_id,
        "reviewer_note": claim.reviewer_note,
        "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
        "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
        "created_at": claim.created_at.isoformat() if claim.created_at else None,
        "updated_at": claim.updated_at.isoformat() if claim.updated_at else None,
    }

    # Include report info
    if claim.report:
        data["report"] = {
            "id": claim.report.id,
            "title": claim.report.title,
            "description": claim.report.description,
            "type": claim.report.type.value,
            "status": claim.report.status.value,
            "category": {
                "id": claim.report.category.id if claim.report.category else None,
                "name": claim.report.category.name if claim.report.category else None,
                "color": claim.report.category.color if claim.report.category else None,
            },
            "location": {
                "id": claim.report.location.id if claim.report.location else None,
                "name": claim.report.location.name if claim.report.location else None,
                "building": {
                    "name": claim.report.location.building.name if claim.report.location and claim.report.location.building else None,
                } if claim.report.location and claim.report.location.building else None,
            },
            "images": [{"file_path": img.file_path} for img in claim.report.images] if claim.report.images else [],
            "reporter": {
                "id": claim.report.reporter.id if claim.report.reporter else None,
                "display_name": claim.report.reporter.display_name if claim.report.reporter else None,
                "email": claim.report.reporter.email if claim.report.reporter else None,
            } if claim.report.reporter else None,
            "date_lost_found": claim.report.incident_date.isoformat() if claim.report.incident_date else None,
            "color": claim.report.color,
            "brand": claim.report.brand,
        }

    # Include claimant info
    if claim.claimant:
        data["claimant"] = {
            "id": claim.claimant.id,
            "display_name": claim.claimant.display_name,
            "email": claim.claimant.email,
            "phone": claim.claimant.phone if hasattr(claim.claimant, "phone") else None,
        }

    # Include reviewer info
    if claim.reviewer:
        data["reviewer"] = {
            "id": claim.reviewer.id,
            "display_name": claim.reviewer.display_name,
            "email": claim.reviewer.email,
        }

    return data


@claims_bp.get("/claims")
@login_required_custom
def get_claims():
    """
    Get paginated list of claims.
    Query parameters:
    - page: page number (default 1)
    - per_page: items per page (default 10, max 50)
    - status: filter by status (PENDING, UNDER_REVIEW, APPROVED, REJECTED, DISPUTED, WITHDRAWN)
    - role: 'my-claims' to filter by current user, 'reviewer' for review queue
    - search: text search on report item_name
    - sort_by: created_at or updated_at (default created_at)
    - sort_order: asc or desc (default desc)
    """

    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 10, type=int), 50)
    status_filter = request.args.get("status")
    role = request.args.get("role")
    search = request.args.get("search")
    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")

    # Build query
    query = Claim.query

    # Filter by current user's claims (my-claims) or review queue
    if role == "my-claims":
        query = query.filter(Claim.claimant_id == current_user.profile.id)
    elif role == "reviewer":
        # Reviewer sees claims for reports that need review
        query = query.filter(Claim.report.has(Report.status.in_([ReportStatus.CLAIM_REQUESTED, ReportStatus.UNDER_VERIFICATION])))
    else:
        # Default: show my claims
        if current_user.profile.role not in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR):
            query = query.filter(Claim.claimant_id == current_user.profile.id)

    # Filter by status
    if status_filter:
        try:
            query = query.filter(Claim.status == ClaimStatus(status_filter))
        except ValueError:
            return jsonify({"message": f"Invalid status. Valid values: {[s.value for s in ClaimStatus]}"}), 400

    # Search by report item name
    if search:
        query = query.join(Report).filter(
            Report.item_name.ilike(f"%{search}%")
        )

    # Sorting
    if sort_order.lower() == "asc":
        if sort_by == "updated_at":
            query = query.order_by(Claim.updated_at.asc())
        else:
            query = query.order_by(Claim.created_at.asc())
    else:
        query = query.order_by(Claim.created_at.desc())

    # Pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    claims = pagination.items

    claims_data = [_serialize_claim(claim) for claim in claims]

    return jsonify({
        "claims": claims_data,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total_pages": pagination.pages,
            "total_items": pagination.total,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    }), 200


@claims_bp.get("/claims/<int:claim_id>")
@login_required_custom
def get_claim(claim_id: int):
    """
    Get a single claim with full details.
    Only the claimant, reporter, or admin/moderator can view.
    """
    claim = Claim.query.get(claim_id)

    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    # Check authorization
    is_owner = claim.claimant_id == current_user.profile.id
    is_reporter = claim.report and claim.report.reporter_id == current_user.profile.id
    is_admin = current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)

    if not is_owner and not is_reporter and not is_admin:
        return jsonify({"message": "Not authorized to view this claim"}), 403

    return jsonify({
        "id": claim.id,
        "status": claim.status.value,
        "claim_note": claim.claim_note,
        "ownership_verification_answer": claim.ownership_verification_answer,
        "reviewer_id": claim.reviewer_id,
        "reviewer_note": claim.reviewer_note,
        "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
        "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
        "created_at": claim.created_at.isoformat() if claim.created_at else None,
        "updated_at": claim.updated_at.isoformat() if claim.updated_at else None,
        "report": {
            "id": claim.report.id if claim.report else None,
            "title": claim.report.title if claim.report else None,
            "description": claim.report.description if claim.report else None,
            "type": claim.report.type.value if claim.report else None,
            "status": claim.report.status.value if claim.report else None,
            "category": {
                "id": claim.report.category.id if claim.report and claim.report.category else None,
                "name": claim.report.category.name if claim.report and claim.report.category else None,
                "color": claim.report.category.color if claim.report and claim.report.category else None,
            } if claim.report and claim.report.category else None,
            "location": {
                "id": claim.report.location.id if claim.report and claim.report.location else None,
                "name": claim.report.location.name if claim.report and claim.report.location else None,
                "building": {
                    "name": claim.report.location.building.name if claim.report and claim.report.location and claim.report.location.building else None,
                } if claim.report and claim.report.location and claim.report.location.building else None,
            } if claim.report and claim.report.location else None,
            "images": [{"file_path": img.file_path} for img in claim.report.images] if claim.report and claim.report.images else [],
            "reporter": {
                "id": claim.report.reporter.id if claim.report and claim.report.reporter else None,
                "display_name": claim.report.reporter.display_name if claim.report and claim.report.reporter else None,
                "email": claim.report.reporter.email if claim.report and claim.report.reporter else None,
            } if claim.report and claim.report.reporter else None,
            "color": claim.report.color if claim.report else None,
            "brand": claim.report.brand if claim.report else None,
            "date_lost_found": claim.report.incident_date.isoformat() if claim.report and claim.report.incident_date else None,
        } if claim.report else None,
        "claimant": {
            "id": claim.claimant.id,
            "display_name": claim.claimant.display_name,
            "email": claim.claimant.email,
        } if claim.claimant else None,
    }), 200


@claims_bp.post("/claims")
@login_required_custom
@csrf_protected
def create_claim():
    """
    Create a new claim on a FOUND item report.
    Body JSON:
    {
        "report_id": int,
        "claim_note": string (optional),
        "ownership_verification_answer": string (optional)
    }
    Only users with STUDENT or STAFF role can file claims.
    The report must be a FOUND report in ACTIVE or CLAIM_REQUESTED status.
    """
    from app import db

    data = request.get_json()
    if data is None:
        return jsonify({"message": "Request body must be JSON"}), 400

    report_id = data.get("report_id")
    if not report_id:
        return jsonify({"message": "report_id is required"}), 400

    # Get the report
    report = Report.query.get(report_id)
    if not report:
        return jsonify({"message": "Report not found"}), 404

    # Check report type
    if report.report_type != ReportType.FOUND:
        return jsonify({"message": "Can only claim FOUND items"}), 400

    # Check report status - REPORTED is allowed for newly created found items
    if report.status not in (ReportStatus.REPORTED, ReportStatus.ACTIVE, ReportStatus.CLAIM_REQUESTED):
        return jsonify({"message": f"Report is not available for claiming (status: {report.status.value})"}), 400

    # Check if user already has a claim on this report
    existing_claim = Claim.query.filter_by(report_id=report_id, claimant_id=current_user.profile.id).first()
    if existing_claim:
        return jsonify({"message": "You already have a claim on this report"}), 400

    # Create the claim
    claim = Claim(
        report_id=report_id,
        claimant_id=current_user.profile.id,
        claim_note=data.get("claim_note"),
        ownership_verification_answer=data.get("ownership_verification_answer"),
        status=ClaimStatus.PENDING,
    )

    db.session.add(claim)
    db.session.flush()  # assign claim.id (server-generated PK) before audit log

    # Audit log for claim creation
    audit_log = AuditLog(
        actor_id=current_user.profile.id,
        actor_email=current_user.profile.email,
        action="claim_create",
        resource_type="claim",
        resource_id=claim.id,
        detail=f"Created claim on report {report_id}: {report.item_name}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    # Update report status to CLAIM_REQUESTED
    report.status = ReportStatus.CLAIM_REQUESTED

    db.session.commit()

    # Notify the report owner (finder) that a claim was submitted
    if report.reporter_id:
        notify(
            user_id=report.reporter_id,
            notification_type=NotificationType.CLAIM_SUBMITTED,
            title="New Claim Submitted",
            message=f"A claim has been submitted for your found item '{report.item_name}'.",
            claim_id=claim.id,
            report_id=report.id,
        )

    return jsonify({
        "message": "Claim created successfully",
        "claim": _serialize_claim(claim),
    }), 201


@claims_bp.patch("/claims/<int:claim_id>")
@login_required_custom
@csrf_protected
def update_claim(claim_id: int):
    """
    Update a claim (status change, reviewer note).
    Body JSON:
    {
        "status": "APPROVED" | "REJECTED" | "UNDER_REVIEW" | "DISPUTED" | "WITHDRAWN",
        "reviewer_note": string (optional)
    }
    Only ADMIN, SUPERADMIN, or MODERATOR can update status.
    Claimants can only withdraw their own pending claims.
    """
    from app import db

    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    data = request.get_json()
    if data is None:
        return jsonify({"message": "Request body must be JSON"}), 400

    new_status = data.get("status")
    if not new_status:
        return jsonify({"message": "status is required"}), 400

    try:
        new_status_enum = ClaimStatus(new_status)
    except ValueError:
        return jsonify({"message": f"Invalid status. Valid values: {[s.value for s in ClaimStatus]}"}), 400

    # Check authorization
    is_owner = claim.claimant_id == current_user.profile.id
    is_admin = current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)

    if not is_admin and not is_owner:
        return jsonify({"message": "Not authorized to update this claim"}), 403

    # If owner, can only withdraw
    if is_owner and not is_admin:
        if new_status_enum != ClaimStatus.WITHDRAWN:
            return jsonify({"message": "Claimants can only withdraw their own claims"}), 400

    # If no status change, just update reviewer note
    if claim.status == new_status_enum:
        if "reviewer_note" in data:
            claim.reviewer_note = data.get("reviewer_note")
            db.session.commit()
            return jsonify({"message": "Reviewer note updated", "claim": _serialize_claim(claim)}), 200
        return jsonify({"message": "Claim already has this status"}), 400

    # For admins - validate status transition
    if is_admin:
        valid_transitions = {
            ClaimStatus.PENDING: {ClaimStatus.UNDER_REVIEW, ClaimStatus.APPROVED, ClaimStatus.REJECTED, ClaimStatus.DISPUTED, ClaimStatus.WITHDRAWN},
            ClaimStatus.UNDER_REVIEW: {ClaimStatus.APPROVED, ClaimStatus.REJECTED, ClaimStatus.DISPUTED},
            ClaimStatus.APPROVED: set(),  # Terminal state
            ClaimStatus.REJECTED: set(),  # Terminal state
            ClaimStatus.DISPUTED: {ClaimStatus.APPROVED, ClaimStatus.REJECTED},
            ClaimStatus.WITHDRAWN: set(),  # Terminal state
        }
        allowed = valid_transitions.get(claim.status, set())
        if new_status_enum not in allowed:
            return jsonify({"message": f"Invalid status transition from {claim.status.value} to {new_status_enum.value}"}), 400

    # Update claim
    old_status = claim.status
    claim.status = new_status_enum
    claim.reviewer_id = current_user.profile.id
    claim.reviewer_note = data.get("reviewer_note")
    claim.reviewed_at = datetime.now(UTC)

    # Audit log for claim approval
    if new_status_enum == ClaimStatus.APPROVED:
        audit_log = AuditLog(
            actor_id=current_user.profile.id,
            actor_email=current_user.profile.email,
            action="claim_approve",
            resource_type="claim",
            resource_id=claim.id,
            detail=f"Approved claim {claim.id} on report {claim.report_id}",
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string[:500] if request.user_agent else None,
        )
        db.session.add(audit_log)

    # Update report status
    if claim.report:
        if new_status_enum == ClaimStatus.APPROVED:
            claim.report.status = ReportStatus.APPROVED
        elif new_status_enum == ClaimStatus.WITHDRAWN:
            claim.report.status = ReportStatus.ACTIVE
        if not claim.handover_at and new_status_enum == ClaimStatus.APPROVED:
            claim.handover_at = datetime.now(UTC)

    db.session.commit()

    # Notify the claimant about status changes
    reviewer_note = data.get("reviewer_note") or ""
    if new_status_enum == ClaimStatus.APPROVED:
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.CLAIM_APPROVED,
            title="Claim Approved",
            message=f"Your claim for '{claim.report.item_name}' has been approved. {reviewer_note}".strip(),
            claim_id=claim.id,
            report_id=claim.report_id,
        )
    elif new_status_enum == ClaimStatus.REJECTED:
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.CLAIM_REJECTED,
            title="Claim Rejected",
            message=f"Your claim for '{claim.report.item_name}' has been rejected. {reviewer_note}".strip(),
            claim_id=claim.id,
            report_id=claim.report_id,
        )

    return jsonify({
        "message": "Claim updated",
        "claim": _serialize_claim(claim),
    }), 200


@claims_bp.post("/claims/<int:claim_id>/handover")
@login_required_custom
@csrf_protected
def create_handover(claim_id: int):
    """
    Create a handover token for an approved claim.
    Returns a token that the claimant can use to confirm handover.
    """
    from datetime import UTC, datetime, timedelta

    from app import db
    from app.models.handover import Handover, HandoverStatus

    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    # Check authorization - only the claimant can create handover
    is_claimant = claim.claimant_id == current_user.profile.id
    is_admin = current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)

    if not is_claimant and not is_admin:
        return jsonify({"message": "Not authorized"}), 403

    # Claim must be approved
    if claim.status != ClaimStatus.APPROVED:
        return jsonify({"message": "Claim must be approved before handover"}), 400

    # Check if handover already exists for this claim
    existing_handover = Handover.query.filter_by(claim_id=claim_id).first()
    if existing_handover:
        return jsonify({"message": "Handover already exists for this claim"}), 400

    # Generate token and create handover record
    token = Handover.generate_token()
    token_hash = Handover.hash_token(token)
    expires_at = datetime.now(UTC) + timedelta(hours=24)

    handover = Handover(
        claim_id=claim_id,
        token_hash=token_hash,
        expires_at=expires_at,
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    return jsonify({
        "message": "Handover token generated",
        "token": token,
        "expires_at": expires_at.isoformat(),
        "claim_id": claim_id,
    }), 201


@claims_bp.post("/claims/<int:claim_id>/handover/confirm")
@login_required_custom
@csrf_protected
def confirm_handover(claim_id: int):
    """
    Confirm handover using the token.
    This marks the claim as having been handed over.
    """
    from app import db

    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    data = request.get_json()
    token = data.get("token") if data else None

    if not token:
        return jsonify({"message": "token is required"}), 400

    # Check authorization - only the claimant can confirm
    is_claimant = claim.claimant_id == current_user.profile.id
    is_admin = current_user.profile.role in (UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.MODERATOR)

    if not is_claimant and not is_admin:
        return jsonify({"message": "Not authorized"}), 403

    # Claim must be approved
    if claim.status != ClaimStatus.APPROVED:
        return jsonify({"message": "Claim must be approved before handover"}), 400

    # Mark as handed over
    claim.handover_at = datetime.now(UTC)

    # Update report status to RETURNED
    if claim.report:
        claim.report.status = ReportStatus.RETURNED

    db.session.commit()

    return jsonify({
        "message": "Handover confirmed",
        "claim": _serialize_claim(claim),
    }), 200
