import logging
import smtplib
from email.message import EmailMessage
from ssl import create_default_context
from asyncio import to_thread

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class EmailService:
    async def send_verification_email(self, email: str, token: str) -> None:
        settings = get_settings()
        verification_url = f"{settings.app_frontend_url}/verify-email?token={token}"
        subject = "Verify your email"
        text_body = (
            "Your verification code is:\n"
            f"{token}\n\n"
            "You can also verify your account using this link:\n"
            f"{verification_url}\n"
        )
        html_body = (
            "<p>Your verification code is:</p>"
            f"<p><strong>{token}</strong></p>"
            "<p>You can also verify your account using this link:</p>"
            f'<p><a href="{verification_url}">{verification_url}</a></p>'
        )
        await self._send_email(
            to_email=email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            fallback_log_message=f"Verification email for {email}: {verification_url}",
        )

    async def send_password_reset_email(self, email: str, token: str) -> None:
        settings = get_settings()
        reset_url = f"{settings.app_frontend_url}/reset-password?token={token}"
        subject = "Reset your password"
        text_body = (
            "Your password reset token is:\n"
            f"{token}\n\n"
            "You can also reset your password using this link:\n"
            f"{reset_url}\n"
        )
        html_body = (
            "<p>Your password reset token is:</p>"
            f"<p><strong>{token}</strong></p>"
            "<p>You can also reset your password using this link:</p>"
            f'<p><a href="{reset_url}">{reset_url}</a></p>'
        )
        await self._send_email(
            to_email=email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            fallback_log_message=f"Password reset email for {email}: {reset_url}",
        )

    async def _send_email(
        self,
        *,
        to_email: str,
        subject: str,
        text_body: str,
        html_body: str | None = None,
        fallback_log_message: str | None = None,
    ) -> None:
        settings = get_settings()
        if not settings.smtp_host:
            logger.info(fallback_log_message or text_body.strip())
            return

        message = EmailMessage()
        message["From"] = settings.email_from
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(text_body)
        if html_body:
            message.add_alternative(html_body, subtype="html")

        await to_thread(self._deliver_email, settings.smtp_host, settings.smtp_port, settings.smtp_username, settings.smtp_password.get_secret_value() if settings.smtp_password else None, message)

    def _deliver_email(
        self,
        host: str,
        port: int | None,
        username: str | None,
        password: str | None,
        message: EmailMessage,
    ) -> None:
        smtp_port = port or 587
        if smtp_port == 465:
            client: smtplib.SMTP = smtplib.SMTP_SSL(host, smtp_port, timeout=10)
        else:
            client = smtplib.SMTP(host, smtp_port, timeout=10)
            client.ehlo()
            client.starttls(context=create_default_context())

        try:
            client.ehlo()
            if username and password:
                client.login(username, password)
            client.send_message(message)
        finally:
            client.quit()


def get_email_service() -> EmailService:
    return EmailService()
