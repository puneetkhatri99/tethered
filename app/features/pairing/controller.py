from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import success_response
from app.features.auth.models import User
from app.features.pairing.schemas import JoinPairingCodeRequest, JoinPairingCodeResponse
from app.features.pairing.service import PairingService


class PairingController:
    @staticmethod
    async def current_pairing_code(current_user: User, db: AsyncSession) -> dict:
        result = await PairingService(db).get_current_pairing_code(current_user)
        return success_response(
            data=result.model_dump(mode="json"),
            message="Pairing code fetched successfully.",
            code="PAIRING_CODE_FETCHED",
        )

    @staticmethod
    async def join_pairing_code(
        payload: JoinPairingCodeRequest,
        current_user: User,
        db: AsyncSession,
    ) -> dict:
        pair = await PairingService(db).join_pairing_code(
            current_user=current_user,
            code=payload.code,
        )
        result = JoinPairingCodeResponse(pair_id=pair.id)
        return success_response(
            data=result.model_dump(mode="json"),
            message="Pairing successful.",
            code="PAIRING_CREATED",
        )
