from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import secrets
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.email.service import EmailService
from app.core.security import create_access_token, generate_secure_token, hash_password, hash_token, verify_password
from app.features.auth.constants import ACCESS_TOKEN_TYPE, USER_STATUS_ACTIVE
from app.features.auth.exceptions import (
    EmailAlreadyExistsException,
    InvalidCredentialsException,
    InvalidOrExpiredTokenException,
    UserDisabledException,
)
from app.features.auth.models import User
from app.features.auth.repository import AuthRepository
from app.features.auth.schemas import (
    AuthTokenResponse,
    AuthUserResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenResponse,
    SignupRequest,
)
from app.features.auth.utils import normalize_email


@dataclass(frozen=True)
class SessionMetadata:
    user_agent: str | None = None
    ip_address: str | None = None


class AuthService:
    def __init__(self, db: AsyncSession, email_service: EmailService):
        self.db = db
        self.repository = AuthRepository(db)
        self.email_service = email_service
        self.settings = get_settings()

    async def signup(self, payload: SignupRequest) -> None:
        email = normalize_email(str(payload.email))
        existing_user = await self.repository.get_user_by_email(email)
        if existing_user:
            if not existing_user.email_verified:
                await self._send_verification_email(existing_user)
                return
            raise EmailAlreadyExistsException()

        user = await self.repository.create_user(
            email=email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )
        await self._send_verification_email(user, revoke_existing_tokens=False)

    async def login(self, payload: LoginRequest, metadata: SessionMetadata) -> AuthTokenResponse:
        email = normalize_email(str(payload.email))
        user = await self.repository.get_user_by_email(email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise InvalidCredentialsException()
        self._ensure_active_user(user)

        refresh_token = generate_secure_token()
        await self.repository.create_refresh_session(
            user_id=user.id,
            refresh_token_hash=hash_token(refresh_token),
            expires_at=self._now() + timedelta(days=self.settings.refresh_token_expire_days),
            user_agent=metadata.user_agent,
            ip_address=metadata.ip_address,
        )
        await self.db.commit()
        return AuthTokenResponse(
            access_token=self._create_user_access_token(user),
            refresh_token=refresh_token,
            token_type=ACCESS_TOKEN_TYPE,
            expires_in=self.settings.access_token_expire_minutes * 60,
            user=AuthUserResponse.model_validate(user),
        )

    async def verify_email(self, email: str, otp: str) -> AuthUserResponse:
        user = await self.repository.get_user_by_email(normalize_email(email))
        if not user:
            raise InvalidOrExpiredTokenException()

        verification_token = await self.repository.get_active_verification_token(
            user_id=user.id,
            token_hash=self._hash_verification_otp(user.id, otp),
        )
        now = self._now()
        if (
            not verification_token
            or verification_token.used_at is not None
            or verification_token.revoked_at is not None
            or verification_token.expires_at <= now
        ):
            raise InvalidOrExpiredTokenException()

        user.email_verified = True
        user.email_verified_at = now
        verification_token.used_at = now
        await self.db.commit()
        await self.db.refresh(user)
        return AuthUserResponse.model_validate(user)

    async def resend_verification_email(self, email: str) -> None:
        user = await self.repository.get_user_by_email(normalize_email(email))
        if not user or user.email_verified:
            return

        await self._send_verification_email(user)

    async def refresh(self, refresh_token: str, metadata: SessionMetadata) -> RefreshTokenResponse:
        session = await self.repository.get_refresh_session_by_hash(hash_token(refresh_token))
        now = self._now()
        if not session or session.revoked_at is not None or session.expires_at <= now:
            raise InvalidOrExpiredTokenException()

        user = await self.repository.get_user_by_id(session.user_id)
        if not user:
            raise InvalidOrExpiredTokenException()
        self._ensure_active_user(user)

        new_refresh_token = generate_secure_token()
        new_session = await self.repository.create_refresh_session(
            user_id=user.id,
            refresh_token_hash=hash_token(new_refresh_token),
            expires_at=now + timedelta(days=self.settings.refresh_token_expire_days),
            user_agent=metadata.user_agent or session.user_agent,
            ip_address=metadata.ip_address or session.ip_address,
        )
        session.revoked_at = now
        session.last_used_at = now
        session.replaced_by_session_id = new_session.id
        await self.db.commit()
        return RefreshTokenResponse(
            access_token=self._create_user_access_token(user),
            refresh_token=new_refresh_token,
            token_type=ACCESS_TOKEN_TYPE,
            expires_in=self.settings.access_token_expire_minutes * 60,
        )

    async def logout(self, refresh_token: str) -> None:
        session = await self.repository.get_refresh_session_by_hash(hash_token(refresh_token))
        if session and session.revoked_at is None:
            session.revoked_at = self._now()
            await self.db.commit()

    async def forgot_password(self, email: str) -> None:
        user = await self.repository.get_user_by_email(normalize_email(email))
        if not user:
            return

        raw_token = generate_secure_token()
        await self.repository.revoke_active_password_reset_tokens(user.id)
        await self.repository.create_password_reset_token(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=self._now() + timedelta(hours=self.settings.password_reset_token_expire_hours),
        )
        await self.db.commit()
        await self.email_service.send_password_reset_email(user.email, raw_token)

    async def reset_password(self, token: str, password: str) -> None:
        reset_token = await self.repository.get_password_reset_token(hash_token(token))
        now = self._now()
        if (
            not reset_token
            or reset_token.used_at is not None
            or reset_token.revoked_at is not None
            or reset_token.expires_at <= now
        ):
            raise InvalidOrExpiredTokenException()

        user = await self.repository.get_user_by_id(reset_token.user_id)
        if not user:
            raise InvalidOrExpiredTokenException()

        user.password_hash = hash_password(password)
        reset_token.used_at = now
        await self.db.commit()

    async def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise InvalidCredentialsException()
        user.password_hash = hash_password(payload.new_password)
        await self.db.commit()

    def _create_user_access_token(self, user: User) -> str:
        return create_access_token(
            subject=user.id,
            claims={
                "email_verified": user.email_verified,
                "active_partnership_id": (
                    str(user.active_partnership_id) if user.active_partnership_id else None
                ),
            },
        )

    def _ensure_active_user(self, user: User) -> None:
        if user.status != USER_STATUS_ACTIVE:
            raise UserDisabledException()

    async def _send_verification_email(
        self,
        user: User,
        *,
        revoke_existing_tokens: bool = True,
    ) -> None:
        otp = f"{secrets.randbelow(1_000_000):06d}"
        if revoke_existing_tokens:
            await self.repository.revoke_active_verification_tokens(user.id)
        await self.repository.create_email_verification_token(
            user_id=user.id,
            token_hash=self._hash_verification_otp(user.id, otp),
            expires_at=self._now() + timedelta(minutes=10),
        )
        await self.db.commit()
        await self.email_service.send_verification_email(user.email, otp)

    def _hash_verification_otp(self, user_id: UUID, otp: str) -> str:
        return hash_token(f"{self.settings.jwt_secret_key.get_secret_value()}:{user_id}:{otp}")

    def _now(self) -> datetime:
        return datetime.now(UTC)
