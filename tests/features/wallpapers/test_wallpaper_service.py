from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.features.wallpapers.exceptions import (
    InvalidOperationVersionException,
    PartnershipNotFoundException,
    UnauthorizedWallpaperAccessException,
    WallpaperNotFoundException,
)
from app.features.wallpapers.models import WALLPAPER_STATUS_ACTIVE, WALLPAPER_STATUS_DELETED
from app.features.wallpapers.schemas import SaveWallpaperRequest
from app.features.wallpapers.service import WallpaperService


@pytest.mark.asyncio
async def test_save_wallpaper_creates_first_wallpaper_and_sets_active_wallpaper():
    user_id = uuid4()
    pair = SimpleNamespace(
        id=uuid4(),
        user_a_id=user_id,
        user_b_id=uuid4(),
        active_wallpaper_id=None,
    )
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    db = _FakeDb()
    repository = _FakeRepository(pair=pair)
    service = _service(db=db, repository=repository)
    payload = _payload()

    result = await service.save_wallpaper(current_user=user, payload=payload)

    assert result.id == payload.wallpaper_id
    assert result.version == 1
    assert result.metadata["sourceType"] == "edited"
    assert result.metadata["width"] == 1080
    assert pair.active_wallpaper_id == payload.wallpaper_id
    assert repository.created_wallpaper.created_by == user_id
    assert db.commits == 1
    assert db.refreshed == [repository.created_wallpaper]


@pytest.mark.asyncio
async def test_save_wallpaper_updates_active_wallpaper_and_increments_version():
    user_id = uuid4()
    wallpaper_id = uuid4()
    pair = SimpleNamespace(
        id=uuid4(),
        user_a_id=user_id,
        user_b_id=uuid4(),
        active_wallpaper_id=wallpaper_id,
    )
    wallpaper = _wallpaper(id=wallpaper_id, pair_id=pair.id, version=3)
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    service = _service(repository=_FakeRepository(pair=pair, wallpapers={wallpaper_id: wallpaper}))

    result = await service.save_wallpaper(
        current_user=user,
        payload=_payload(wallpaper_id=wallpaper_id, client_version=3),
    )

    assert result.version == 4
    assert wallpaper.version == 4
    assert wallpaper.last_updated_by == user_id
    assert wallpaper.metadata_["height"] == 1920
    assert service.publisher.events[0][0] == pair.id
    assert service.publisher.events[0][1] == "wallpaper.updated"
    assert service.publisher.events[0][2]["image_url"] == "https://cdn.example.com/rendered.webp"


@pytest.mark.asyncio
async def test_save_wallpaper_replaces_active_wallpaper_with_newer_upload():
    user_id = uuid4()
    old_wallpaper_id = uuid4()
    new_wallpaper_id = uuid4()
    pair = SimpleNamespace(
        id=uuid4(),
        user_a_id=user_id,
        user_b_id=uuid4(),
        active_wallpaper_id=old_wallpaper_id,
    )
    old_wallpaper = _wallpaper(id=old_wallpaper_id, pair_id=pair.id, version=3)
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    repository = _FakeRepository(pair=pair, wallpapers={old_wallpaper_id: old_wallpaper})
    service = _service(repository=repository)

    result = await service.save_wallpaper(
        current_user=user,
        payload=_payload(wallpaper_id=new_wallpaper_id, client_version=1),
    )

    assert result.id == new_wallpaper_id
    assert result.version == 4
    assert pair.active_wallpaper_id == new_wallpaper_id
    assert old_wallpaper.status == WALLPAPER_STATUS_DELETED
    assert old_wallpaper.deleted_at is not None
    assert repository.wallpapers[new_wallpaper_id].status == WALLPAPER_STATUS_ACTIVE


@pytest.mark.asyncio
async def test_save_wallpaper_rejects_stale_client_version():
    user_id = uuid4()
    wallpaper_id = uuid4()
    pair = SimpleNamespace(
        id=uuid4(),
        user_a_id=user_id,
        user_b_id=uuid4(),
        active_wallpaper_id=wallpaper_id,
    )
    wallpaper = _wallpaper(id=wallpaper_id, pair_id=pair.id, version=4)
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    service = _service(repository=_FakeRepository(pair=pair, wallpapers={wallpaper_id: wallpaper}))

    with pytest.raises(InvalidOperationVersionException):
        await service.save_wallpaper(
            current_user=user,
            payload=_payload(wallpaper_id=wallpaper_id, client_version=3),
        )


@pytest.mark.asyncio
async def test_save_wallpaper_rejects_unpaired_user():
    user = SimpleNamespace(id=uuid4(), active_partnership_id=None)
    service = _service()

    with pytest.raises(PartnershipNotFoundException):
        await service.save_wallpaper(current_user=user, payload=_payload())


@pytest.mark.asyncio
async def test_delete_wallpaper_rejects_wallpaper_outside_pair():
    user_id = uuid4()
    pair = SimpleNamespace(id=uuid4(), user_a_id=user_id, user_b_id=uuid4(), active_wallpaper_id=None)
    other_wallpaper = _wallpaper(pair_id=uuid4())
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    service = _service(
        repository=_FakeRepository(pair=pair, wallpapers={other_wallpaper.id: other_wallpaper})
    )

    with pytest.raises(UnauthorizedWallpaperAccessException):
        await service.delete_wallpaper(current_user=user, wallpaper_id=other_wallpaper.id)


@pytest.mark.asyncio
async def test_delete_wallpaper_soft_deletes_and_clears_active_wallpaper():
    user_id = uuid4()
    wallpaper_id = uuid4()
    pair = SimpleNamespace(
        id=uuid4(),
        user_a_id=user_id,
        user_b_id=uuid4(),
        active_wallpaper_id=wallpaper_id,
    )
    wallpaper = _wallpaper(id=wallpaper_id, pair_id=pair.id, version=2)
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    db = _FakeDb()
    service = _service(db=db, repository=_FakeRepository(pair=pair, wallpapers={wallpaper_id: wallpaper}))

    deleted_wallpaper_id, version = await service.delete_wallpaper(
        current_user=user,
        wallpaper_id=wallpaper_id,
    )

    assert deleted_wallpaper_id == wallpaper_id
    assert version == 3
    assert wallpaper.status == WALLPAPER_STATUS_DELETED
    assert wallpaper.deleted_at is not None
    assert wallpaper.last_updated_by == user_id
    assert pair.active_wallpaper_id is None
    assert db.commits == 1
    assert service.publisher.events[0][0] == pair.id
    assert service.publisher.events[0][1] == "wallpaper.deleted"
    assert service.publisher.events[0][2]["version"] == 3


@pytest.mark.asyncio
async def test_delete_wallpaper_rejects_missing_wallpaper():
    user_id = uuid4()
    pair = SimpleNamespace(id=uuid4(), user_a_id=user_id, user_b_id=uuid4(), active_wallpaper_id=None)
    user = SimpleNamespace(id=user_id, active_partnership_id=pair.id)
    service = _service(repository=_FakeRepository(pair=pair))

    with pytest.raises(WallpaperNotFoundException):
        await service.delete_wallpaper(current_user=user, wallpaper_id=uuid4())


def _payload(wallpaper_id=None, client_version=0):
    return SaveWallpaperRequest(
        wallpaper_id=wallpaper_id or uuid4(),
        s3_bucket="tethered-wallpapers",
        s3_key="wallpapers/pair/wallpaper/rendered.webp",
        image_url="https://cdn.example.com/rendered.webp",
        thumbnail_s3_key="wallpapers/pair/wallpaper/thumbnail.webp",
        thumbnail_url="https://cdn.example.com/thumbnail.webp",
        width=1080,
        height=1920,
        source_type="edited",
        background_color="#ffffff",
        edit_data={"layers": []},
        client_version=client_version,
    )


def _wallpaper(id=None, pair_id=None, version=1, status=WALLPAPER_STATUS_ACTIVE):
    return SimpleNamespace(
        id=id or uuid4(),
        pair_id=pair_id or uuid4(),
        created_by=uuid4(),
        last_updated_by=uuid4(),
        s3_bucket="old-bucket",
        s3_key="old-key",
        image_url=None,
        thumbnail_s3_key=None,
        thumbnail_url=None,
        status=status,
        version=version,
        metadata_={"sourceType": "edited", "width": 1, "height": 1},
        updated_at=datetime.now(UTC),
        deleted_at=None,
    )


def _service(db=None, repository=None):
    service = WallpaperService.__new__(WallpaperService)
    service.db = db or _FakeDb()
    service.repository = repository or _FakeRepository()
    service.publisher = _FakePublisher()
    return service


class _FakeDb:
    def __init__(self):
        self.commits = 0
        self.refreshed = []

    async def commit(self):
        self.commits += 1

    async def refresh(self, model):
        self.refreshed.append(model)


class _FakeRepository:
    def __init__(self, *, pair=None, wallpapers=None):
        self.pair = pair
        self.wallpapers = wallpapers or {}
        self.created_wallpaper = None

    async def get_active_pair_for_update(self, pair_id):
        return self.pair if self.pair and self.pair.id == pair_id else None

    async def get_active_pair(self, pair_id):
        return self.pair if self.pair and self.pair.id == pair_id else None

    async def get_wallpaper_for_update(self, wallpaper_id):
        return self.wallpapers.get(wallpaper_id)

    async def get_wallpaper(self, wallpaper_id):
        return self.wallpapers.get(wallpaper_id)

    async def create_wallpaper(self, **kwargs):
        wallpaper = _wallpaper(
            id=kwargs["wallpaper_id"],
            pair_id=kwargs["pair_id"],
            version=kwargs["version"],
        )
        wallpaper.created_by = kwargs["created_by"]
        wallpaper.last_updated_by = kwargs["last_updated_by"]
        wallpaper.s3_bucket = kwargs["s3_bucket"]
        wallpaper.s3_key = kwargs["s3_key"]
        wallpaper.image_url = kwargs["image_url"]
        wallpaper.thumbnail_s3_key = kwargs["thumbnail_s3_key"]
        wallpaper.thumbnail_url = kwargs["thumbnail_url"]
        wallpaper.metadata_ = kwargs["metadata"]
        self.wallpapers[wallpaper.id] = wallpaper
        self.created_wallpaper = wallpaper
        return wallpaper


class _FakePublisher:
    def __init__(self):
        self.events = []

    async def publish(self, pair_id, event_type, payload):
        self.events.append((pair_id, event_type, payload))
