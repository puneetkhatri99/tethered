import asyncio
import json
from uuid import UUID

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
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

    @staticmethod
    async def stream_wallpaper_events(
        request: Request,
        current_user: User,
        db: AsyncSession,
    ) -> StreamingResponse:
        service = WallpaperService(db)
        pair_id, snapshot = await service.get_current_wallpaper_snapshot(current_user)
        subscription = await service.publisher.subscribe(pair_id)

        async def event_generator():
            yield WallpaperController._sse_event(
                "wallpaper.snapshot",
                {"wallpaper": snapshot.model_dump(mode="json") if snapshot else None},
            )
            try:
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        event = await asyncio.wait_for(subscription.queue.get(), timeout=15)
                    except asyncio.TimeoutError:
                        yield ": heartbeat\n\n"
                        continue
                    yield WallpaperController._sse_event(event.event_type, event.payload)
            finally:
                await service.publisher.unsubscribe(subscription)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @staticmethod
    def _sse_event(event_type: str, payload: dict) -> str:
        data = json.dumps(jsonable_encoder(payload), separators=(",", ":"))
        return f"event: {event_type}\ndata: {data}\n\n"
