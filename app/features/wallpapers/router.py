from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_response, success_response
from app.features.auth.dependencies import require_verified_user
from app.features.auth.models import User
from app.features.wallpapers.controller import WallpaperController
from app.features.wallpapers.schemas import SaveWallpaperRequest


router = APIRouter(prefix="/wallpapers", tags=["Wallpapers"])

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

SAVE_WALLPAPER_EXAMPLE = success_response(
    data={
        "wallpaper": {
            "id": "8f704a2b-61f8-44e2-b3a9-3b85ad9b6236",
            "pair_id": "e8e1e4be-9ad4-4d1f-9394-4a9c3f7c10eb",
            "image_url": "https://cdn.example.com/rendered.webp",
            "thumbnail_url": "https://cdn.example.com/thumbnail.webp",
            "status": "active",
            "version": 1,
            "metadata": {"sourceType": "edited"},
            "updated_at": "2026-06-25T00:00:00Z",
            "deleted_at": None,
        }
    },
    message="Wallpaper saved successfully.",
    code="WALLPAPER_SAVED",
)

DELETE_WALLPAPER_EXAMPLE = success_response(
    data={"wallpaper_id": "8f704a2b-61f8-44e2-b3a9-3b85ad9b6236", "version": 2, "deleted": True},
    message="Wallpaper deleted successfully.",
    code="WALLPAPER_DELETED",
)

WALLPAPER_EVENTS_RESPONSE = {
    200: {
        "description": "Server-sent events stream.",
        "content": {
            "text/event-stream": {
                "schema": {"type": "string"},
                "example": 'event: wallpaper.snapshot\ndata: {"wallpaper":null}\n\n',
            }
        },
    }
}


@router.post("", responses={**PROTECTED_RESPONSES, 200: {"content": {"application/json": {"example": SAVE_WALLPAPER_EXAMPLE}}}})
async def save_wallpaper(
    payload: SaveWallpaperRequest,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await WallpaperController.save_wallpaper(payload, current_user, db)


@router.get("/events", responses={**PROTECTED_RESPONSES, **WALLPAPER_EVENTS_RESPONSE})
async def stream_wallpaper_events(
    request: Request,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    return await WallpaperController.stream_wallpaper_events(request, current_user, db)


@router.delete(
    "/{wallpaper_id}",
    responses={**PROTECTED_RESPONSES, 200: {"content": {"application/json": {"example": DELETE_WALLPAPER_EXAMPLE}}}},
)
async def delete_wallpaper(
    wallpaper_id: UUID,
    current_user: User = Depends(require_verified_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await WallpaperController.delete_wallpaper(wallpaper_id, current_user, db)
