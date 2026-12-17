"""
backend/app/api/v1/notifications.py
Notifications blueprint: in-app notifications with list, unread count, mark as read.
Uses Flask-Login sessions, Flask-WTF CSRF, Flask-Limiter rate limiting.
"""

from datetime import UTC, datetime
from flask import Blueprint, jsonify, request
from flask_login import current_user

from app import db
from app.models.notification import Notification, NotificationType
from app.api.v1.auth import csrf_protected
from app.utils.notifications import notify

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("/notifications")
def list_notifications():
    """
    List notifications for the current user.
    Supports pagination and filtering by read status.
    Query params: page, per_page, is_read, type
    """
    if not current_user.is_authenticated:
        return jsonify({"message": "Authentication required"}), 401

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    is_read = request.args.get("is_read")
    notification_type = request.args.get("type")

    query = Notification.query.filter_by(user_id=current_user.profile.id)

    if is_read is not None:
        if is_read.lower() in ("true", "1", "yes"):
            query = query.filter_by(is_read=True)
        elif is_read.lower() in ("false", "0", "no"):
            query = query.filter_by(is_read=False)

    if notification_type:
        try:
            query = query.filter_by(type=NotificationType(notification_type))
        except ValueError:
            return jsonify({"message": "Invalid notification type"}), 400

    query = query.order_by(Notification.created_at.desc())

    total = query.count()
    notifications = query.offset((page - 1) * per_page).limit(per_page).all()

    notifications_data = []
    for n in notifications:
        notifications_data.append({
            "id": n.id,
            "type": n.type.value,
            "title": n.title,
            "message": n.message,
            "claim_id": n.claim_id,
            "report_id": n.report_id,
            "is_read": n.is_read,
            "read_at": n.read_at.isoformat() if n.read_at else None,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        })

    return jsonify({
        "notifications": notifications_data,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
    }), 200


@notifications_bp.get("/notifications/unread-count")
def unread_count():
    """
    Get count of unread notifications for the current user.
    """
    if not current_user.is_authenticated:
        return jsonify({"message": "Authentication required"}), 401

    count = Notification.query.filter_by(
        user_id=current_user.profile.id,
        is_read=False
    ).count()

    return jsonify({"unread_count": count}), 200


@notifications_bp.patch("/notifications/<int:notification_id>/read")
@csrf_protected
def mark_as_read(notification_id):
    """
    Mark a specific notification as read.
    """
    if not current_user.is_authenticated:
        return jsonify({"message": "Authentication required"}), 401

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=current_user.profile.id
    ).first()

    if not notification:
        return jsonify({"message": "Notification not found"}), 404

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(UTC)
        db.session.commit()

    return jsonify({
        "message": "Notification marked as read",
        "notification": {
            "id": notification.id,
            "is_read": notification.is_read,
            "read_at": notification.read_at.isoformat() if notification.read_at else None,
        }
    }), 200


@notifications_bp.post("/notifications/read-all")
@csrf_protected
def mark_all_as_read():
    """
    Mark all unread notifications as read for the current user.
    """
    if not current_user.is_authenticated:
        return jsonify({"message": "Authentication required"}), 401

    unread_notifications = Notification.query.filter_by(
        user_id=current_user.profile.id,
        is_read=False
    ).all()

    now = datetime.now(UTC)
    for n in unread_notifications:
        n.is_read = True
        n.read_at = now

    db.session.commit()

    return jsonify({
        "message": f"Marked {len(unread_notifications)} notifications as read",
        "count": len(unread_notifications)
    }), 200