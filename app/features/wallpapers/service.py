from datetime import UTC, datetime
import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.features.auth.models import User
from app.features.pairing.models import Pair
from app.features.wallpapers.exceptions import (
    InvalidOperationVersionException,
    PartnershipNotFoundException,
    UnauthorizedWallpaperAccessException,
    WallpaperNotFoundException,
)
from app.features.wallpapers.models import WALLPAPER_STATUS_ACTIVE, WALLPAPER_STATUS_DELETED, Wallpaper
from app.features.wallpapers.publisher import WallpaperEventPublisher
from app.features.wallpapers.repository import WallpaperRepository
from app.features.wallpapers.schemas import SaveWallpaperRequest, WallpaperResponse


logger = logging.getLogger(__name__)


class WallpaperService:
    def __init__(
        self,
        db: AsyncSession,
        publisher: WallpaperEventPublisher | None = None,
    ):
        self.db = db
        self.repository = WallpaperRepository(db)
        self.publisher = publisher or WallpaperEventPublisher()

    async def save_wallpaper(
        self,
        *,
        current_user: User,
        payload: SaveWallpaperRequest,
    ) -> WallpaperResponse:
        pair = await self._get_current_pair_for_update(current_user)
        current_wallpaper = await self._get_current_active_wallpaper_for_update(pair)

        if current_wallpaper:
            if payload.wallpaper_id != current_wallpaper.id:
                raise UnauthorizedWallpaperAccessException()
            if payload.client_version < current_wallpaper.version:
                raise InvalidOperationVersionException()
            wallpaper = self._update_wallpaper(
                current_wallpaper,
                current_user=current_user,
                payload=payload,
                version=current_wallpaper.version + 1,
            )
        else:
            existing_wallpaper = await self.repository.get_wallpaper_for_update(payload.wallpaper_id)
            if existing_wallpaper:
                raise UnauthorizedWallpaperAccessException()
            wallpaper = await self.repository.create_wallpaper(
                wallpaper_id=payload.wallpaper_id,
                pair_id=pair.id,
                created_by=current_user.id,
                last_updated_by=current_user.id,
                s3_bucket=payload.s3_bucket,
                s3_key=payload.s3_key,
                image_url=payload.image_url,
                thumbnail_s3_key=payload.thumbnail_s3_key,
                thumbnail_url=payload.thumbnail_url,
                version=1,
                metadata=self._metadata_from_payload(payload),
            )

        pair.active_wallpaper_id = wallpaper.id
        await self.db.commit()
        await self.db.refresh(wallpaper)

        response = self._response_from_wallpaper(wallpaper)
        await self.publisher.publish(
            "WALLPAPER_UPDATED",
            {
                "pair_id": str(pair.id),
                "wallpaper_id": str(wallpaper.id),
                "updated_by": str(current_user.id),
                "version": wallpaper.version,
            },
        )
        logger.info(
            "wallpaper_saved",
            extra={
                "pair_id": str(pair.id),
                "wallpaper_id": str(wallpaper.id),
                "user_id": str(current_user.id),
                "version": wallpaper.version,
            },
        )
        return response

    async def delete_wallpaper(self, *, current_user: User, wallpaper_id: UUID) -> tuple[UUID, int]:
        pair = await self._get_current_pair_for_update(current_user)
        wallpaper = await self.repository.get_wallpaper_for_update(wallpaper_id)

        if not wallpaper:
            raise WallpaperNotFoundException()
        if wallpaper.pair_id != pair.id:
            raise UnauthorizedWallpaperAccessException()
        if wallpaper.status == WALLPAPER_STATUS_DELETED:
            raise WallpaperNotFoundException()

        wallpaper.status = WALLPAPER_STATUS_DELETED
        wallpaper.deleted_at = datetime.now(UTC)
        wallpaper.last_updated_by = current_user.id
        wallpaper.version += 1
        pair.active_wallpaper_id = None

        await self.db.commit()
        await self.db.refresh(wallpaper)

        await self.publisher.publish(
            "WALLPAPER_DELETED",
            {
                "pair_id": str(pair.id),
                "wallpaper_id": str(wallpaper.id),
                "deleted_by": str(current_user.id),
                "version": wallpaper.version,
            },
        )
        logger.info(
            "wallpaper_deleted",
            extra={
                "pair_id": str(pair.id),
                "wallpaper_id": str(wallpaper.id),
                "user_id": str(current_user.id),
                "version": wallpaper.version,
            },
        )
        return wallpaper.id, wallpaper.version

    async def _get_current_pair_for_update(self, current_user: User) -> Pair:
        if not current_user.active_partnership_id:
            raise PartnershipNotFoundException()

        pair = await self.repository.get_active_pair_for_update(current_user.active_partnership_id)
        if not pair:
            raise PartnershipNotFoundException()
        if current_user.id not in {pair.user_a_id, pair.user_b_id}:
            raise PartnershipNotFoundException()
        return pair

    async def _get_current_active_wallpaper_for_update(self, pair: Pair) -> Wallpaper | None:
        if not pair.active_wallpaper_id:
            return None
        wallpaper = await self.repository.get_wallpaper_for_update(pair.active_wallpaper_id)
        if not wallpaper or wallpaper.pair_id != pair.id or wallpaper.status != WALLPAPER_STATUS_ACTIVE:
            raise WallpaperNotFoundException()
        return wallpaper

    def _update_wallpaper(
        self,
        wallpaper: Wallpaper,
        *,
        current_user: User,
        payload: SaveWallpaperRequest,
        version: int,
    ) -> Wallpaper:
        wallpaper.last_updated_by = current_user.id
        wallpaper.s3_bucket = payload.s3_bucket
        wallpaper.s3_key = payload.s3_key
        wallpaper.image_url = payload.image_url
        wallpaper.thumbnail_s3_key = payload.thumbnail_s3_key
        wallpaper.thumbnail_url = payload.thumbnail_url
        wallpaper.status = WALLPAPER_STATUS_ACTIVE
        wallpaper.version = version
        wallpaper.deleted_at = None
        wallpaper.metadata_ = self._metadata_from_payload(payload)
        return wallpaper

    def _metadata_from_payload(self, payload: SaveWallpaperRequest) -> dict:
        metadata = {
            "sourceType": payload.source_type,
            "width": payload.width,
            "height": payload.height,
        }
        if payload.background_color:
            metadata["backgroundColor"] = payload.background_color
        if payload.edit_data is not None:
            metadata["editData"] = payload.edit_data
        return metadata

    def _response_from_wallpaper(self, wallpaper: Wallpaper) -> WallpaperResponse:
        return WallpaperResponse(
            id=wallpaper.id,
            pair_id=wallpaper.pair_id,
            image_url=wallpaper.image_url,
            thumbnail_url=wallpaper.thumbnail_url,
            status=wallpaper.status,
            version=wallpaper.version,
            metadata=wallpaper.metadata_,
            updated_at=wallpaper.updated_at,
            deleted_at=wallpaper.deleted_at,
        )
