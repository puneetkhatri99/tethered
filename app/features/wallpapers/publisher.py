import logging
from typing import Any


logger = logging.getLogger(__name__)


class WallpaperEventPublisher:
    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        logger.info("wallpaper_event", extra={"event_type": event_type, "payload": payload})
