import asyncio
from dataclasses import dataclass
import logging
from typing import Any
from uuid import UUID


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WallpaperEvent:
    event_type: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class WallpaperSubscription:
    pair_id: UUID
    queue: asyncio.Queue[WallpaperEvent]


class InMemoryWallpaperEventBroker:
    def __init__(self, *, queue_size: int = 10):
        self.queue_size = queue_size
        self._subscribers: dict[UUID, set[asyncio.Queue[WallpaperEvent]]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, pair_id: UUID) -> WallpaperSubscription:
        queue: asyncio.Queue[WallpaperEvent] = asyncio.Queue(maxsize=self.queue_size)
        async with self._lock:
            self._subscribers.setdefault(pair_id, set()).add(queue)
        return WallpaperSubscription(pair_id=pair_id, queue=queue)

    async def unsubscribe(self, subscription: WallpaperSubscription) -> None:
        async with self._lock:
            subscribers = self._subscribers.get(subscription.pair_id)
            if not subscribers:
                return
            subscribers.discard(subscription.queue)
            if not subscribers:
                self._subscribers.pop(subscription.pair_id, None)

    async def publish(self, pair_id: UUID, event_type: str, payload: dict[str, Any]) -> None:
        async with self._lock:
            subscribers = list(self._subscribers.get(pair_id, set()))

        for queue in subscribers:
            self._enqueue(queue, WallpaperEvent(event_type=event_type, payload=payload))

    async def subscriber_count(self, pair_id: UUID) -> int:
        async with self._lock:
            return len(self._subscribers.get(pair_id, set()))

    def _enqueue(self, queue: asyncio.Queue[WallpaperEvent], event: WallpaperEvent) -> None:
        try:
            queue.put_nowait(event)
            return
        except asyncio.QueueFull:
            self._drop_oldest(queue)

        sync_event = WallpaperEvent(
            event_type="wallpaper.sync_required",
            payload={"reason": "subscriber_queue_full"},
        )
        try:
            queue.put_nowait(sync_event)
        except asyncio.QueueFull:
            logger.warning("wallpaper_sse_queue_full_after_drop")

    def _drop_oldest(self, queue: asyncio.Queue[WallpaperEvent]) -> None:
        try:
            queue.get_nowait()
        except asyncio.QueueEmpty:
            return


wallpaper_event_broker = InMemoryWallpaperEventBroker()


class WallpaperEventPublisher:
    def __init__(self, broker: InMemoryWallpaperEventBroker | None = None):
        self.broker = broker or wallpaper_event_broker

    async def subscribe(self, pair_id: UUID) -> WallpaperSubscription:
        return await self.broker.subscribe(pair_id)

    async def unsubscribe(self, subscription: WallpaperSubscription) -> None:
        await self.broker.unsubscribe(subscription)

    async def publish(self, pair_id: UUID, event_type: str, payload: dict[str, Any]) -> None:
        logger.info("wallpaper_event", extra={"event_type": event_type, "payload": payload})
        await self.broker.publish(pair_id, event_type, payload)
