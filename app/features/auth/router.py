from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.email.service import EmailService, get_email_service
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


@router.get("/me")
async def me(current_user: User = Depends(require_authenticated_user)) -> dict:
    return await AuthController.me(current_user)


@router.post("/verify-email")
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


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    email_service: EmailService = Depends(get_email_service),
) -> dict:
    return await AuthController.change_password(payload, current_user, db, email_service)
