from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import success_response
from app.features.auth.models import User
from app.features.wallpapers.schemas import (
    DeleteWallpaperResponse,
    SaveWallpaperRequest,
    SaveWallpaperResponse,
)
from app.features.wallpapers.service import WallpaperService


class WallpaperController:
    @staticmethod
    async def save_wallpaper(
        payload: SaveWallpaperRequest,
        current_user: User,
        db: AsyncSession,
    ) -> dict:
        wallpaper = await WallpaperService(db).save_wallpaper(
            current_user=current_user,
            payload=payload,
        )
        result = SaveWallpaperResponse(wallpaper=wallpaper)
        return success_response(
            data=result.model_dump(mode="json"),
            message="Wallpaper saved successfully.",
            code="WALLPAPER_SAVED",
        )

    @staticmethod
    async def delete_wallpaper(
        wallpaper_id: UUID,
        current_user: User,
        db: AsyncSession,
    ) -> dict:
        deleted_wallpaper_id, version = await WallpaperService(db).delete_wallpaper(
            current_user=current_user,
            wallpaper_id=wallpaper_id,
        )
        result = DeleteWallpaperResponse(wallpaper_id=deleted_wallpaper_id, version=version)
        return success_response(
            data=result.model_dump(mode="json"),
            message="Wallpaper deleted successfully.",
            code="WALLPAPER_DELETED",
        )
