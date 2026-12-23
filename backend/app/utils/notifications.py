"""
backend/app/utils/notifications.py
Notification helper for creating in-app notifications.
"""

from app import db
from app.models.notification import Notification, NotificationType
from app.models.user import UserProfile
from app.utils.email import email_service


def notify(
    user_id: int,
    notification_type: NotificationType,
    title: str,
    message: str,
    claim_id: int | None = None,
    report_id: int | None = None,
    send_email: bool = False,
    email_subject: str | None = None,
    email_body: str | None = None,
) -> Notification | None:
    """
    Create an in-app notification for a user.

    Args:
        user_id: Target user's profile ID
        notification_type: Type of notification event
        title: Short title for the notification
        message: Detailed message
        claim_id: Optional link to claim
        report_id: Optional link to report
        send_email: Whether to also send email (if SMTP configured)
        email_subject: Custom email subject (defaults to title)
        email_body: Custom email body (defaults to message)

    Returns:
        Notification object if created, None if user not found
    """
    # Verify user exists
    user = UserProfile.query.get(user_id)
    if not user:
        return None

    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title,
        message=message,
        claim_id=claim_id,
        report_id=report_id,
        is_read=False,
    )
    db.session.add(notification)
    db.session.flush()

    if send_email and user.email:
        email_service.send_notification_email(
            email=user.email,
            subject=email_subject or title,
            message=email_body or message,
        )

    return notification
