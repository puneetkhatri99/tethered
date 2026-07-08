from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import UnauthorizedException
from app.core.security import decode_access_token
from app.features.auth.exceptions import EmailNotVerifiedException, UserDisabledException
from app.features.auth.models import User
from app.features.auth.repository import AuthRepository


bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    bearerFormat="JWT",
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException(
            message="Unauthorized.",
            code="UNAUTHORIZED",
        )

    token = credentials.credentials
    payload = decode_access_token(token)
    try:
        user_id = UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise UnauthorizedException(
            message="Invalid or expired token.",
            code="INVALID_OR_EXPIRED_TOKEN",
        ) from exc

    user = await AuthRepository(db).get_user_by_id(user_id)
    if not user:
        raise UnauthorizedException(
            message="Invalid or expired token.",
            code="INVALID_OR_EXPIRED_TOKEN",
        )
    if user.status != "active":
        raise UserDisabledException()
    return user


async def require_authenticated_user(user: User = Depends(get_current_user)) -> User:
    return user


async def require_verified_user(user: User = Depends(require_authenticated_user)) -> User:
    if not user.email_verified:
        raise EmailNotVerifiedException()
    return user
