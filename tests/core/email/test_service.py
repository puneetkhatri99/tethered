from types import SimpleNamespace

import pytest

from app.core.email.service import EmailService


@pytest.mark.asyncio
async def test_send_verification_email_logs_when_smtp_is_not_configured(monkeypatch, caplog):
    monkeypatch.setattr(
        "app.core.email.service.get_settings",
        lambda: SimpleNamespace(
            smtp_host=None,
            email_from="no-reply@example.com",
            app_frontend_url="http://localhost:3000",
        ),
    )

    with caplog.at_level("INFO"):
        await EmailService().send_verification_email("user@example.com", "token-123")

    assert "Verification OTP for user@example.com" in caplog.text
    assert "token-123" in caplog.text


@pytest.mark.asyncio
async def test_send_verification_email_uses_smtp(monkeypatch):
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent["host"] = host
            sent["port"] = port
            sent["timeout"] = timeout
            sent["started_tls"] = False
            sent["logged_in"] = None
            sent["message"] = None

        def ehlo(self):
            sent["ehlo"] = sent.get("ehlo", 0) + 1

        def starttls(self, context):
            sent["started_tls"] = True
            sent["starttls_context"] = context

        def login(self, username, password):
            sent["logged_in"] = (username, password)

        def send_message(self, message):
            sent["message"] = message

        def quit(self):
            sent["quit"] = True

    monkeypatch.setattr(
        "app.core.email.service.get_settings",
        lambda: SimpleNamespace(
            smtp_host="smtp.example.com",
            smtp_port=587,
            smtp_username="mailer@example.com",
            smtp_password=SimpleNamespace(get_secret_value=lambda: "secret"),
            email_from="no-reply@example.com",
            app_frontend_url="http://localhost:3000",
        ),
    )
    monkeypatch.setattr("app.core.email.service.smtplib.SMTP", FakeSMTP)
    monkeypatch.setattr("app.core.email.service.smtplib.SMTP_SSL", FakeSMTP)
    async def fake_to_thread(fn, *args, **kwargs):
        return fn(*args, **kwargs)

    monkeypatch.setattr("app.core.email.service.to_thread", fake_to_thread)

    await EmailService().send_verification_email("user@example.com", "token-123")

    assert sent["host"] == "smtp.example.com"
    assert sent["port"] == 587
    assert sent["started_tls"] is True
    assert sent["logged_in"] == ("mailer@example.com", "secret")
    assert sent["message"]["To"] == "user@example.com"
    assert sent["message"]["Subject"] == "Verify your email"
    assert sent["quit"] is True
