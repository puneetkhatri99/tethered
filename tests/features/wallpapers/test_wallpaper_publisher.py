from uuid import uuid4

import pytest

from app.features.wallpapers.publisher import InMemoryWallpaperEventBroker


@pytest.mark.asyncio
async def test_broker_publishes_only_to_matching_pair():
    broker = InMemoryWallpaperEventBroker()
    pair_id = uuid4()
    other_pair_id = uuid4()
    subscription = await broker.subscribe(pair_id)
    other_subscription = await broker.subscribe(other_pair_id)

    await broker.publish(pair_id, "wallpaper.updated", {"version": 2})

    event = subscription.queue.get_nowait()
    assert event.event_type == "wallpaper.updated"
    assert event.payload == {"version": 2}
    assert other_subscription.queue.empty()


@pytest.mark.asyncio
async def test_broker_unsubscribes_cleanly():
    broker = InMemoryWallpaperEventBroker()
    pair_id = uuid4()
    subscription = await broker.subscribe(pair_id)

    assert await broker.subscriber_count(pair_id) == 1

    await broker.unsubscribe(subscription)

    assert await broker.subscriber_count(pair_id) == 0


@pytest.mark.asyncio
async def test_broker_slow_subscriber_gets_sync_required():
    broker = InMemoryWallpaperEventBroker(queue_size=1)
    pair_id = uuid4()
    subscription = await broker.subscribe(pair_id)

    await broker.publish(pair_id, "wallpaper.updated", {"version": 1})
    await broker.publish(pair_id, "wallpaper.updated", {"version": 2})

    event = subscription.queue.get_nowait()
    assert event.event_type == "wallpaper.sync_required"
    assert event.payload == {"reason": "subscriber_queue_full"}
