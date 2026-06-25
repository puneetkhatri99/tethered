from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.features.auth.dependencies import require_verified_user
from app.features.auth.models import User
from app.features.pairing.controller import PairingController
from app.features.pairing.schemas import JoinPairingCodeRequest


router = APIRouter(prefix="/pairing-codes", tags=["Pairing Codes"])


@router.get("/current")
async def current_pairing_code(
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await PairingController.current_pairing_code(current_user, db)


@router.post("/join", status_code=status.HTTP_201_CREATED)
async def join_pairing_code(
    payload: JoinPairingCodeRequest,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await PairingController.join_pairing_code(payload, current_user, db)
