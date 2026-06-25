from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.auth.models import User
from app.features.pairing.models import PAIR_STATUS_ACTIVE, Pair


class PairingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_for_update(self, user_id: UUID) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id).with_for_update())
        return result.scalar_one_or_none()

    async def get_user_by_pairing_token_for_update(self, pairing_token: str) -> User | None:
        result = await self.db.execute(
            select(User).where(User.pairing_token == pairing_token).with_for_update()
        )
        return result.scalar_one_or_none()

    async def create_pair(self, *, user_a: User, user_b: User) -> Pair:
        pair = Pair(
            user_a_id=user_a.id,
            user_b_id=user_b.id,
            user_a_code=user_a.pairing_token,
            user_b_code=user_b.pairing_token,
            status=PAIR_STATUS_ACTIVE,
        )
        self.db.add(pair)
        await self.db.flush()
        return pair
