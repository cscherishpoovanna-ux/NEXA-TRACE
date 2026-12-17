"""
backend/app/utils/email.py
SMTP email utility for sending OTP and notification emails.
Zero-budget Gmail-compatible SMTP approach using environment variables.
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

from flask import current_app

logger = logging.getLogger(__name__)


class EmailService:
    """SMTP email service using institution-configured settings."""

    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize with Flask app."""
        self.app = app

    def _get_smtp_config(self) -> dict:
        """Get SMTP configuration from InstitutionSettings or app config."""
        # First try InstitutionSettings from database
        try:
            from app.models.institution import InstitutionSettings
            settings = InstitutionSettings.get_settings()
            if settings and settings.smtp_host and settings.smtp_username:
                return {
                    "host": settings.smtp_host,
                    "port": settings.smtp_port or 587,
                    "username": settings.smtp_username,
                    "password": settings.smtp_password,
                    "use_tls": settings.smtp_use_tls if settings.smtp_use_tls is not None else True,
                    "from_email": settings.smtp_from_email or settings.smtp_username,
                    "from_name": settings.smtp_from_name or "NEXA TRACE",
                }
        except Exception as e:
            logger.debug(f"Could not load SMTP from InstitutionSettings: {e}")

        # Fallback to app config (environment variables)
        return {
            "host": current_app.config.get("SMTP_HOST"),
            "port": current_app.config.get("SMTP_PORT", 587),
            "username": current_app.config.get("SMTP_USERNAME"),
            "password": current_app.config.get("SMTP_PASSWORD"),
            "use_tls": current_app.config.get("SMTP_USE_TLS", True),
            "from_email": current_app.config.get("SMTP_FROM_EMAIL"),
            "from_name": current_app.config.get("SMTP_FROM_NAME", "NEXA TRACE"),
        }

    def _send_email(self, to_email: str, subject: str, html_body: str, text_body: str = None) -> bool:
        """Send email via SMTP."""
        config = self._get_smtp_config()

        if not config["host"] or not config["username"] or not config["password"]:
            logger.warning("SMTP not configured. Email not sent.")
            if current_app.config.get("DEBUG") or current_app.config.get("TESTING"):
                logger.info(f"[DEV EMAIL PREVIEW] To: {to_email}, Subject: {subject}")
                logger.info(f"[DEV EMAIL PREVIEW] HTML: {html_body}")
                return True
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{config['from_name']} <{config['from_email']}>"
            msg["To"] = to_email

            # Add text version
            if text_body:
                msg.attach(MIMEText(text_body, "plain", "utf-8"))
            # Add HTML version
            msg.attach(MIMEText(html_body, "html", "utf-8"))

            # Connect and send
            with smtplib.SMTP(config["host"], config["port"], timeout=10) as server:
                if config["use_tls"]:
                    server.starttls()
                server.login(config["username"], config["password"])
                server.send_message(msg)

            logger.info(f"Email sent successfully to {to_email}")
            return True

        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error sending email to {to_email}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending email to {to_email}: {e}")
            return False

    def send_otp_email(
        self,
        to_email: str,
        otp_code: str,
        purpose: str = "registration",
        institution_name: str = "NEXA TRACE",
        user_name: str | None = None,
    ) -> bool:
        """Send OTP verification email."""
        purpose_text = {
            "registration": "account registration",
            "password_reset": "password reset",
        }.get(purpose, "verification")

        greeting = f"<p style=\"color: #444; margin: 0 0 12px;\">Hello {user_name},</p>" if user_name else ""
        subject = f"{institution_name} — Your OTP for {purpose_text}"
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #111; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #080808; border-radius: 12px; padding: 32px; text-align: center;">
        <div style="background: #D41514; width: 48px; height: 48px; border-radius: 12px; margin: 0 auto 16px; display: flex; align-items: center; justify-content: center;">
            <span style="color: white; font-weight: bold; font-size: 24px;">N</span>
        </div>
        <h1 style="color: white; margin: 0 0 8px; font-size: 24px;">{institution_name}</h1>
        <p style="color: #CDCBCA; margin: 0; font-size: 14px;">College Lost &amp; Found Management System</p>
    </div>

    <div style="background: #F5F5F5; border-radius: 12px; padding: 32px; margin-top: 16px;">
        <h2 style="color: #111; margin: 0 0 16px; font-size: 20px;">Verification Code</h2>
        {greeting}
        <p style="color: #666; margin: 0 0 24px;">Use the code below to complete your {purpose_text}. This code expires in <strong>5 minutes</strong>.</p>

        <div style="background: #080808; border-radius: 8px; padding: 24px; text-align: center; margin-bottom: 24px;">
            <span style="color: #D41514; font-size: 36px; font-weight: bold; letter-spacing: 8px; font-family: 'SF Mono', 'Monaco', monospace;">{otp_code}</span>
        </div>

        <p style="color: #888; font-size: 13px; margin: 0;">
            If you didn't request this code, please ignore this email.
            <br>For security, never share this code with anyone.
        </p>
    </div>

    <p style="color: #888; font-size: 12px; text-align: center; margin-top: 16px;">
        {institution_name} — College Lost &amp; Found Management System
    </p>
</body>
</html>
"""

        text_body = f"""
{institution_name} — Verification Code

Your OTP for {purpose_text} is: {otp_code}

This code expires in 5 minutes.
If you didn't request this code, please ignore this email.
For security, never share this code with anyone.

{institution_name}
"""

        return self._send_email(to_email, subject, html_body, text_body)

    def send_notification_email(self, email: str, subject: str, message: str) -> bool:
        """Send a generic notification email."""
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #111; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #080808; border-radius: 12px; padding: 32px; text-align: center;">
        <div style="background: #D41514; width: 48px; height: 48px; border-radius: 12px; margin: 0 auto 16px; display: flex; align-items: center; justify-content: center;">
            <span style="color: white; font-weight: bold; font-size: 24px;">N</span>
        </div>
        <h1 style="color: white; margin: 0 0 8px; font-size: 24px;">NEXA TRACE</h1>
        <p style="color: #CDCBCA; margin: 0; font-size: 14px;">College Lost &amp; Found Management System</p>
    </div>

    <div style="background: #F5F5F5; border-radius: 12px; padding: 32px; margin-top: 16px;">
        <h2 style="color: #111; margin: 0 0 16px; font-size: 20px;">{subject}</h2>
        <p style="color: #666; margin: 0;">{message}</p>
    </div>

    <p style="color: #888; font-size: 12px; text-align: center; margin-top: 16px;">
        NEXA TRACE — Karavali Institute of Technology
    </p>
</body>
</html>
"""

        text_body = f"""
NEXA TRACE — {subject}

{message}

NEXA TRACE — Karavali Institute of Technology
"""

        return self._send_email(email, subject, html_body, text_body)


# Global instance
email_service = EmailService()