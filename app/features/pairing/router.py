from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_response, success_response
from app.features.auth.dependencies import require_verified_user
from app.features.auth.models import User
from app.features.pairing.controller import PairingController
from app.features.pairing.schemas import JoinPairingCodeRequest


router = APIRouter(prefix="/pairing-codes", tags=["Pairing Codes"])

PROTECTED_RESPONSES = {
    401: {
        "description": "Unauthorized.",
        "content": {"application/json": {"example": error_response(message="Unauthorized.", code="UNAUTHORIZED")}},
    },
    403: {
        "description": "Forbidden.",
        "content": {"application/json": {"example": error_response(message="Forbidden.", code="FORBIDDEN")}},
    },
}

CURRENT_PAIRING_CODE_EXAMPLE = success_response(
    data={"pairing_code": "A8K92L", "paired": False, "pair_id": None},
    message="Pairing code fetched successfully.",
    code="PAIRING_CODE_FETCHED",
)

JOIN_PAIRING_CODE_EXAMPLE = success_response(
    data={"pair_id": "3c9d38c7-37a5-4f08-a9d5-2eb2fb5fb2f7"},
    message="Pairing successful.",
    code="PAIRING_CREATED",
)


@router.get("/current", responses={**PROTECTED_RESPONSES, 200: {"content": {"application/json": {"example": CURRENT_PAIRING_CODE_EXAMPLE}}}})
async def current_pairing_code(
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await PairingController.current_pairing_code(current_user, db)


@router.post(
    "/join",
    status_code=status.HTTP_201_CREATED,
    responses={**PROTECTED_RESPONSES, 201: {"content": {"application/json": {"example": JOIN_PAIRING_CODE_EXAMPLE}}}},
)
async def join_pairing_code(
    payload: JoinPairingCodeRequest,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await PairingController.join_pairing_code(payload, current_user, db)
