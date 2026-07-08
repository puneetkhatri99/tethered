from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.pairing.models import PAIR_STATUS_ACTIVE, Pair
from app.features.wallpapers.models import Wallpaper


class WallpaperRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_pair(self, pair_id: UUID) -> Pair | None:
        result = await self.db.execute(
            select(Pair).where(Pair.id == pair_id, Pair.status == PAIR_STATUS_ACTIVE)
        )
        return result.scalar_one_or_none()

    async def get_active_pair_for_update(self, pair_id: UUID) -> Pair | None:
        result = await self.db.execute(
            select(Pair)
            .where(Pair.id == pair_id, Pair.status == PAIR_STATUS_ACTIVE)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_wallpaper(self, wallpaper_id: UUID) -> Wallpaper | None:
        result = await self.db.execute(select(Wallpaper).where(Wallpaper.id == wallpaper_id))
        return result.scalar_one_or_none()

    async def get_wallpaper_for_update(self, wallpaper_id: UUID) -> Wallpaper | None:
        result = await self.db.execute(
            select(Wallpaper).where(Wallpaper.id == wallpaper_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def create_wallpaper(
        self,
        *,
        wallpaper_id: UUID,
        pair_id: UUID,
        created_by: UUID,
        last_updated_by: UUID,
        s3_bucket: str,
        s3_key: str,
        image_url: str | None,
        thumbnail_s3_key: str | None,
        thumbnail_url: str | None,
        version: int,
        metadata: dict,
    ) -> Wallpaper:
        wallpaper = Wallpaper(
            id=wallpaper_id,
            pair_id=pair_id,
            created_by=created_by,
            last_updated_by=last_updated_by,
            s3_bucket=s3_bucket,
            s3_key=s3_key,
            image_url=image_url,
            thumbnail_s3_key=thumbnail_s3_key,
            thumbnail_url=thumbnail_url,
            version=version,
            metadata_=metadata,
        )
        self.db.add(wallpaper)
        await self.db.flush()
        return wallpaper
