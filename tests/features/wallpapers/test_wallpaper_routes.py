from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient
from fastapi.responses import StreamingResponse

from app.core.database import get_db
from app.features.auth.dependencies import require_verified_user
from app.features.wallpapers.controller import WallpaperController
from app.main import app


async def override_get_db():
    yield object()


def test_save_wallpaper_route_uses_standard_response(monkeypatch):
    user = SimpleNamespace(id=uuid4())
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_verified_user] = lambda: user

    async def fake_save_wallpaper(payload, current_user, db):
        return {
            "success": True,
            "message": "Wallpaper saved successfully.",
            "data": {
                "wallpaper": {
                    "id": str(payload.wallpaper_id),
                    "pair_id": str(uuid4()),
                    "image_url": payload.image_url,
                    "thumbnail_url": payload.thumbnail_url,
                    "status": "active",
                    "version": 1,
                    "metadata": {"sourceType": payload.source_type},
                    "updated_at": "2026-06-25T00:00:00Z",
                    "deleted_at": None,
                }
            },
            "status": {"success": True, "code": "WALLPAPER_SAVED", "details": {}},
        }

    monkeypatch.setattr(WallpaperController, "save_wallpaper", staticmethod(fake_save_wallpaper))

    response = TestClient(app).post("/api/v1/wallpapers", json=_payload_json())

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["wallpaper"]["status"] == "active"
    assert body["status"]["code"] == "WALLPAPER_SAVED"


def test_delete_wallpaper_route_uses_standard_response(monkeypatch):
    user = SimpleNamespace(id=uuid4())
    wallpaper_id = uuid4()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_verified_user] = lambda: user

    async def fake_delete_wallpaper(path_wallpaper_id, current_user, db):
        return {
            "success": True,
            "message": "Wallpaper deleted successfully.",
            "data": {"wallpaper_id": str(path_wallpaper_id), "version": 2, "deleted": True},
            "status": {"success": True, "code": "WALLPAPER_DELETED", "details": {}},
        }

    monkeypatch.setattr(WallpaperController, "delete_wallpaper", staticmethod(fake_delete_wallpaper))

    response = TestClient(app).delete(f"/api/v1/wallpapers/{wallpaper_id}")

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["deleted"] is True
    assert body["status"]["code"] == "WALLPAPER_DELETED"


def test_wallpaper_events_route_returns_sse_stream(monkeypatch):
    user = SimpleNamespace(id=uuid4(), active_partnership_id=uuid4())
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_verified_user] = lambda: user

    async def fake_stream_wallpaper_events(request, current_user, db):
        async def stream():
            yield 'event: wallpaper.snapshot\ndata: {"wallpaper":null}\n\n'

        return StreamingResponse(stream(), media_type="text/event-stream")

    monkeypatch.setattr(
        WallpaperController,
        "stream_wallpaper_events",
        staticmethod(fake_stream_wallpaper_events),
    )

    response = TestClient(app).get("/api/v1/wallpapers/events")

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: wallpaper.snapshot" in response.text


def test_save_wallpaper_route_rejects_invalid_payload():
    app.dependency_overrides[require_verified_user] = lambda: SimpleNamespace(id=uuid4())

    response = TestClient(app).post("/api/v1/wallpapers", json={})

    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 422
    assert response.json()["status"]["code"] == "VALIDATION_ERROR"


def test_wallpaper_routes_require_bearer_token():
    app.dependency_overrides.pop(require_verified_user, None)

    response = TestClient(app).delete(f"/api/v1/wallpapers/{uuid4()}")

    assert response.status_code == 401


def _payload_json():
    return {
        "wallpaper_id": str(uuid4()),
        "s3_bucket": "tethered-wallpapers",
        "s3_key": "wallpapers/pair/wallpaper/rendered.webp",
        "image_url": "https://cdn.example.com/rendered.webp",
        "thumbnail_s3_key": "wallpapers/pair/wallpaper/thumbnail.webp",
        "thumbnail_url": "https://cdn.example.com/thumbnail.webp",
        "width": 1080,
        "height": 1920,
        "source_type": "edited",
        "background_color": "#ffffff",
        "edit_data": {"layers": []},
        "client_version": 0,
    }
