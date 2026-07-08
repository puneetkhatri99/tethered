from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.email.service import EmailService
from app.core.responses import success_response
from app.features.auth.models import User
from app.features.auth.schemas import (
    AuthUserResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    ResendVerificationEmailRequest,
    ResetPasswordRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from app.features.auth.service import AuthService, SessionMetadata
from app.features.auth.utils import request_ip


class AuthController:
    @staticmethod
    async def signup(payload: SignupRequest, db: AsyncSession, email_service: EmailService) -> dict:
        await AuthService(db, email_service).signup(payload)
        return success_response(
            data=None,
            message="Signup successful. Please verify your email.",
            code="SIGNUP_SUCCESS",
        )

    @staticmethod
    async def login(
        payload: LoginRequest,
        request: Request,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        result = await AuthService(db, email_service).login(payload, AuthController._metadata(request))
        return success_response(
            data=result.model_dump(mode="json"),
            message="Login successful.",
            code="LOGIN_SUCCESS",
        )

    @staticmethod
    async def logout(payload: LogoutRequest, db: AsyncSession, email_service: EmailService) -> dict:
        await AuthService(db, email_service).logout(payload.refresh_token)
        return success_response(data=None, message="Logout successful.", code="LOGOUT_SUCCESS")

    @staticmethod
    async def refresh(
        payload: RefreshTokenRequest,
        request: Request,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        result = await AuthService(db, email_service).refresh(
            payload.refresh_token,
            AuthController._metadata(request),
        )
        return success_response(
            data=result.model_dump(mode="json"),
            message="Token refreshed successfully.",
            code="TOKEN_REFRESHED",
        )

    @staticmethod
    async def me(current_user: User) -> dict:
        user = AuthUserResponse.model_validate(current_user)
        return success_response(
            data={"user": user.model_dump(mode="json")},
            message="Current user fetched successfully.",
            code="CURRENT_USER_FETCHED",
        )

    @staticmethod
    async def verify_email(
        payload: VerifyEmailRequest,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        user = await AuthService(db, email_service).verify_email(str(payload.email), payload.otp)
        return success_response(
            data={"user": user.model_dump(mode="json")},
            message="Email verified successfully.",
            code="EMAIL_VERIFIED",
        )

    @staticmethod
    async def resend_verification_email(
        payload: ResendVerificationEmailRequest,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        await AuthService(db, email_service).resend_verification_email(str(payload.email))
        return success_response(
            data=None,
            message="If the account exists and needs verification, a verification email has been sent.",
            code="VERIFICATION_EMAIL_SENT",
        )

    @staticmethod
    async def forgot_password(
        payload: ForgotPasswordRequest,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        await AuthService(db, email_service).forgot_password(str(payload.email))
        return success_response(
            data=None,
            message="If the account exists, a password reset email has been sent.",
            code="PASSWORD_RESET_EMAIL_SENT",
        )

    @staticmethod
    async def reset_password(
        payload: ResetPasswordRequest,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        await AuthService(db, email_service).reset_password(payload.token, payload.password)
        return success_response(
            data=None,
            message="Password reset successfully.",
            code="PASSWORD_RESET",
        )

    @staticmethod
    async def change_password(
        payload: ChangePasswordRequest,
        current_user: User,
        db: AsyncSession,
        email_service: EmailService,
    ) -> dict:
        await AuthService(db, email_service).change_password(current_user, payload)
        return success_response(
            data=None,
            message="Password changed successfully.",
            code="PASSWORD_CHANGED",
        )

    @staticmethod
    def _metadata(request: Request) -> SessionMetadata:
        return SessionMetadata(
            user_agent=request.headers.get("user-agent"),
            ip_address=request_ip(request),
        )
