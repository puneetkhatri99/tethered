from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import SecretStr

from app.core.security import generate_secure_token, hash_password, hash_token, verify_password
from app.features.auth.exceptions import (
    EmailAlreadyExistsException,
    EmailNotVerifiedException,
    InvalidOrExpiredTokenException,
)
from app.features.auth.dependencies import require_verified_user
from app.features.auth.schemas import LoginRequest, SignupRequest
from app.features.auth.service import AuthService


def test_password_hashing_round_trip():
    password_hash = hash_password("Password123")

    assert password_hash != "Password123"
    assert verify_password("Password123", password_hash) is True
    assert verify_password("WrongPassword123", password_hash) is False


def test_token_hashing_is_stable_and_does_not_store_raw_token():
    token = generate_secure_token()

    assert len(token) >= 64
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != token


@pytest.mark.asyncio
async def test_verified_only_dependency_rejects_unverified_user():
    user = SimpleNamespace(email_verified=False)

    with pytest.raises(EmailNotVerifiedException):
        await require_verified_user(user)


@pytest.mark.asyncio
async def test_refresh_rejects_reused_or_revoked_session(monkeypatch):
    service = AuthService.__new__(AuthService)
    service.db = SimpleNamespace()
    service.settings = SimpleNamespace(refresh_token_expire_days=30, access_token_expire_minutes=15)
    service.repository = SimpleNamespace()
    service.repository.get_refresh_session_by_hash = _async_return(
        SimpleNamespace(
            revoked_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(days=1),
            user_id=uuid4(),
        )
    )
    monkeypatch.setattr("app.features.auth.service.hash_token", lambda token: "hashed")

    with pytest.raises(InvalidOrExpiredTokenException):
        await service.refresh("opaque-refresh-token", SimpleNamespace(user_agent=None, ip_address=None))


@pytest.mark.asyncio
async def test_signup_resends_verification_for_existing_unverified_user():
    user = SimpleNamespace(id=uuid4(), email="puneet@example.com", email_verified=False)
    calls = SimpleNamespace(commits=0, revoked=0, tokens=0, sent=[])

    async def commit():
        calls.commits += 1

    async def revoke_active_verification_tokens(user_id):
        calls.revoked += 1
        assert user_id == user.id

    async def create_email_verification_token(**kwargs):
        calls.tokens += 1
        assert kwargs["user_id"] == user.id

    async def send_verification_email(email, token):
        calls.sent.append((email, token))

    service = AuthService.__new__(AuthService)
    service.db = SimpleNamespace(commit=commit)
    service.settings = SimpleNamespace(jwt_secret_key=SecretStr("test-secret"))
    service.repository = SimpleNamespace(
        get_user_by_email=_async_return(user),
        revoke_active_verification_tokens=revoke_active_verification_tokens,
        create_email_verification_token=create_email_verification_token,
    )
    service.email_service = SimpleNamespace(send_verification_email=send_verification_email)

    await service.signup(SignupRequest(email="Puneet@example.com", password="Password123"))

    assert calls.revoked == 1
    assert calls.tokens == 1
    assert calls.commits == 1
    assert len(calls.sent) == 1
    assert calls.sent[0][0] == "puneet@example.com"
    assert len(calls.sent[0][1]) == 6
    assert calls.sent[0][1].isdigit()


@pytest.mark.asyncio
async def test_verify_email_matches_otp_to_email():
    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        email="puneet@example.com",
        display_name=None,
        avatar_url=None,
        email_verified=False,
        email_verified_at=None,
        active_partnership_id=None,
    )
    token = SimpleNamespace(
        used_at=None,
        revoked_at=None,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    calls = SimpleNamespace(commits=0, refreshed=None, email=None, token_hash=None)

    async def get_user_by_email(email):
        calls.email = email
        return user

    async def get_active_verification_token(**kwargs):
        calls.token_hash = kwargs["token_hash"]
        assert kwargs["user_id"] == user_id
        return token

    async def commit():
        calls.commits += 1

    async def refresh(refreshed_user):
        calls.refreshed = refreshed_user

    service = AuthService.__new__(AuthService)
    service.db = SimpleNamespace(commit=commit, refresh=refresh)
    service.settings = SimpleNamespace(jwt_secret_key=SecretStr("test-secret"))
    service.repository = SimpleNamespace(
        get_user_by_email=get_user_by_email,
        get_active_verification_token=get_active_verification_token,
    )

    result = await service.verify_email("Puneet@example.com", "123456")

    assert calls.email == "puneet@example.com"
    assert calls.token_hash == hash_token(f"test-secret:{user_id}:123456")
    assert user.email_verified is True
    assert token.used_at is not None
    assert calls.commits == 1
    assert calls.refreshed is user
    assert result.email == "puneet@example.com"


@pytest.mark.asyncio
async def test_signup_rejects_existing_verified_user():
    service = AuthService.__new__(AuthService)
    service.repository = SimpleNamespace(
        get_user_by_email=_async_return(SimpleNamespace(email_verified=True))
    )

    with pytest.raises(EmailAlreadyExistsException):
        await service.signup(SignupRequest(email="puneet@example.com", password="Password123"))


@pytest.mark.asyncio
async def test_login_creates_session_without_device_fields(monkeypatch):
    user = SimpleNamespace(
        id=uuid4(),
        email="puneet@example.com",
        password_hash="hashed-password",
        status="active",
        email_verified=True,
        display_name=None,
        avatar_url=None,
        active_partnership_id=None,
    )
    session_kwargs = {}

    async def create_refresh_session(**kwargs):
        session_kwargs.update(kwargs)

    async def commit():
        return None

    service = AuthService.__new__(AuthService)
    service.db = SimpleNamespace(commit=commit)
    service.settings = SimpleNamespace(refresh_token_expire_days=30, access_token_expire_minutes=15)
    service.repository = SimpleNamespace(
        get_user_by_email=_async_return(user),
        create_refresh_session=create_refresh_session,
    )
    monkeypatch.setattr("app.features.auth.service.verify_password", lambda password, hashed: True)
    monkeypatch.setattr("app.features.auth.service.generate_secure_token", lambda: "refresh-token")
    monkeypatch.setattr("app.features.auth.service.hash_token", lambda token: f"hashed-{token}")
    monkeypatch.setattr("app.features.auth.service.create_access_token", lambda **kwargs: "access-token")

    result = await service.login(
        LoginRequest(email="puneet@example.com", password="Password123"),
        SimpleNamespace(user_agent="pytest", ip_address="127.0.0.1"),
    )

    assert result.refresh_token == "refresh-token"
    assert "device_id" not in session_kwargs
    assert "device_name" not in session_kwargs
    assert "platform" not in session_kwargs
    assert session_kwargs["user_agent"] == "pytest"


def _async_return(value):
    async def inner(*args, **kwargs):
        return value

    return inner
