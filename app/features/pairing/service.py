from sqlalchemy.ext.asyncio import AsyncSession

from app.features.auth.models import User
from app.features.pairing.exceptions import (
    CannotJoinOwnCodeException,
    CurrentUserAlreadyPairedException,
    PairCodeRequiredException,
    PairingCodeNotFoundException,
    TargetUserAlreadyPairedException,
)
from app.features.pairing.models import Pair
from app.features.pairing.repository import PairingRepository
from app.features.pairing.schemas import CurrentPairingCodeResponse


class PairingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = PairingRepository(db)

    async def get_current_pairing_code(self, current_user: User) -> CurrentPairingCodeResponse:
        return CurrentPairingCodeResponse(
            pairing_code=current_user.pairing_token,
            paired=current_user.paired,
            pair_id=current_user.active_partnership_id,
        )

    async def join_pairing_code(self, *, current_user: User, code: str) -> Pair:
        normalized_code = code.strip().upper()
        if not normalized_code:
            raise PairCodeRequiredException()

        locked_current_user = await self.repository.get_user_for_update(current_user.id)
        if not locked_current_user or locked_current_user.paired:
            raise CurrentUserAlreadyPairedException()

        target_user = await self.repository.get_user_by_pairing_token_for_update(normalized_code)
        if not target_user:
            raise PairingCodeNotFoundException()

        if target_user.id == locked_current_user.id:
            raise CannotJoinOwnCodeException()

        if target_user.paired:
            raise TargetUserAlreadyPairedException()

        pair = await self.repository.create_pair(user_a=target_user, user_b=locked_current_user)

        target_user.paired = True
        target_user.active_partnership_id = pair.id
        locked_current_user.paired = True
        locked_current_user.active_partnership_id = pair.id

        await self.db.commit()
        await self.db.refresh(pair)
        return pair
