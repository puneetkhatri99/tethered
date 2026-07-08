from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.features.auth.dependencies import require_verified_user
from app.features.auth.models import User
from app.features.wallpapers.controller import WallpaperController
from app.features.wallpapers.schemas import SaveWallpaperRequest


router = APIRouter(prefix="/wallpapers", tags=["Wallpapers"])


@router.post("")
async def save_wallpaper(
    payload: SaveWallpaperRequest,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await WallpaperController.save_wallpaper(payload, current_user, db)


@router.get("/events")
async def stream_wallpaper_events(
    request: Request,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    return await WallpaperController.stream_wallpaper_events(request, current_user, db)


@router.delete("/{wallpaper_id}")
async def delete_wallpaper(
    wallpaper_id: UUID,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await WallpaperController.delete_wallpaper(wallpaper_id, current_user, db)
