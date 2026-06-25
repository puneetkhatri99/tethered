from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.database import get_db
from app.features.auth.dependencies import require_verified_user
from app.features.pairing.controller import PairingController
from app.main import app


async def override_get_db():
    yield object()


def test_current_pairing_code_route_uses_standard_response(monkeypatch):
    user = SimpleNamespace(id=uuid4())
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_verified_user] = lambda: user

    async def fake_current_pairing_code(current_user, db):
        return {
            "success": True,
            "message": "Pairing code fetched successfully.",
            "data": {"pairing_code": "A8K92L", "paired": False, "pair_id": None},
            "status": {"success": True, "code": "PAIRING_CODE_FETCHED", "details": {}},
        }

    monkeypatch.setattr(
        PairingController,
        "current_pairing_code",
        staticmethod(fake_current_pairing_code),
    )

    response = TestClient(app).get("/api/v1/pairing-codes/current")

    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["pairing_code"] == "A8K92L"
    assert body["status"]["code"] == "PAIRING_CODE_FETCHED"


def test_join_pairing_code_route_rejects_invalid_payload():
    app.dependency_overrides[require_verified_user] = lambda: SimpleNamespace(id=uuid4())

    response = TestClient(app).post("/api/v1/pairing-codes/join", json={})

    app.dependency_overrides.pop(require_verified_user, None)
    assert response.status_code == 422
    assert response.json()["status"]["code"] == "VALIDATION_ERROR"


def test_pairing_routes_require_bearer_token():
    app.dependency_overrides.pop(require_verified_user, None)

    response = TestClient(app).get("/api/v1/pairing-codes/current")

    assert response.status_code == 401
