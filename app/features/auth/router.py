from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.email.service import EmailService, get_email_service
from app.core.responses import error_response, success_response
from app.core.rate_limit import rate_limit
from app.features.auth.controller import AuthController
from app.features.auth.dependencies import require_authenticated_user
from app.features.auth.models import User
from app.features.auth.schemas import (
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


router = APIRouter(prefix="/auth", tags=["Auth"])

AUTH_ERROR_RESPONSES = {
    401: {
        "description": "Unauthorized.",
        "content": {"application/json": {"example": error_response(message="Unauthorized.", code="UNAUTHORIZED")}},
    },
    403: {
        "description": "Forbidden.",
        "content": {"application/json": {"example": error_response(message="Forbidden.", code="FORBIDDEN")}},
    },
}

CURRENT_USER_EXAMPLE = success_response(
    data={
        "user": {
            "id": "0d9d7a8d-8e1d-4d83-9e2e-0f8d7c3f6d3b",
            "email": "puneet@example.com",
            "display_name": "Puneet",
            "avatar_url": None,
            "email_verified": True,
            "active_partnership_id": None,
            "created_at": "2026-06-25T00:00:00Z",
        }
    },
    message="Current user fetched successfully.",
    code="CURRENT_USER_FETCHED",
)

CHANGE_PASSWORD_EXAMPLE = success_response(
    data=None,
    message="Password changed successfully.",
    code="PASSWORD_CHANGED",
)

VERIFY_OTP_EXAMPLE = success_response(
    data={
        "user": {
            "id": "0d9d7a8d-8e1d-4d83-9e2e-0f8d7c3f6d3b",
            "email": "puneet@example.com",
            "display_name": "Puneet",
            "avatar_url": None,
            "email_verified": True,
            "active_partnership_id": None,
        }
    },
    message="Email verified successfully.",
    code="EMAIL_VERIFIED",
)


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    # dependencies=[Depends(rate_limit("auth.signup", limit=5, window_seconds=3600))],
)
async def signup(
    payload: SignupRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.signup(payload, db, email_service)


@router.post(
    "/login",
    dependencies=[Depends(rate_limit("auth.login", limit=5, window_seconds=60))],
)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.login(payload, request, db, email_service)


@router.post("/logout")
async def logout(
    payload: LogoutRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.logout(payload, db, email_service)


@router.post(
    "/refresh",
    dependencies=[Depends(rate_limit("auth.refresh", limit=30, window_seconds=60))],
)
async def refresh(
    payload: RefreshTokenRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.refresh(payload, request, db, email_service)


@router.get("/me", responses={**AUTH_ERROR_RESPONSES, 200: {"content": {"application/json": {"example": CURRENT_USER_EXAMPLE}}}})
async def me(current_user: User = Depends(require_authenticated_user)) -> dict:
    return await AuthController.me(current_user)


@router.post("/verify-email", include_in_schema=False)
@router.post(
    "/verify-otp",
    summary="Verify signup OTP",
    description="Verifies the 6-digit OTP sent to the user's email and marks that user as verified.",
    responses={
        200: {"content": {"application/json": {"example": VERIFY_OTP_EXAMPLE}}},
        401: {
            "description": "Invalid or expired OTP.",
            "content": {
                "application/json": {
                    "example": error_response(
                        message="Invalid or expired token.",
                        code="INVALID_OR_EXPIRED_TOKEN",
                    )
                }
            },
        },
    },
)
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.verify_email(payload, db, email_service)


@router.post(
    "/resend-verification-email",
    dependencies=[Depends(rate_limit("auth.resend_verification", limit=3, window_seconds=3600))],
)
async def resend_verification_email(
    payload: ResendVerificationEmailRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.resend_verification_email(payload, db, email_service)


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit("auth.forgot_password", limit=3, window_seconds=3600))],
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.forgot_password(payload, db, email_service)


@router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.reset_password(payload, db, email_service)


@router.post(
    "/change-password",
    responses={**AUTH_ERROR_RESPONSES, 200: {"content": {"application/json": {"example": CHANGE_PASSWORD_EXAMPLE}}}},
)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.change_password(payload, current_user, db, email_service)
