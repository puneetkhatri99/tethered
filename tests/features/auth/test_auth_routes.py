from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.email.service import get_email_service
from app.core.rate_limit import _buckets
from app.features.auth.controller import AuthController
from app.main import app


async def override_get_db():
    yield object()


def override_get_email_service():
    return object()


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_email_service] = override_get_email_service


def test_signup_route_uses_standard_response(monkeypatch):
    _buckets.clear()

    async def fake_signup(payload, db, email_service):
        return {
            "success": True,
            "message": "Signup successful. Please verify your email.",
            "data": None,
            "status": {"success": True, "code": "SIGNUP_SUCCESS", "details": {}},
        }

    monkeypatch.setattr(AuthController, "signup", staticmethod(fake_signup))

    response = TestClient(app).post(
        "/api/v1/auth/signup",
        json={
            "email": "Puneet@example.com",
            "password": "Password123",
            "display_name": "Puneet",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"] is None
    assert body["status"]["code"] == "SIGNUP_SUCCESS"


def test_signup_route_rejects_invalid_password():
    _buckets.clear()
    response = TestClient(app).post(
        "/api/v1/auth/signup",
        json={
            "email": "puneet@example.com",
            "password": "password",
            "display_name": "Puneet",
        },
    )

    assert response.status_code == 422
    assert response.json()["status"]["code"] == "VALIDATION_ERROR"


def test_verify_otp_route_accepts_email_and_otp(monkeypatch):
    async def fake_verify_email(payload, db, email_service):
        return {
            "success": True,
            "message": "Email verified successfully.",
            "data": None,
            "status": {"success": True, "code": "EMAIL_VERIFIED", "details": {}},
        }

    monkeypatch.setattr(AuthController, "verify_email", staticmethod(fake_verify_email))

    response = TestClient(app).post(
        "/api/v1/auth/verify-otp",
        json={"email": "Puneet@example.com", "otp": "123456"},
    )

    assert response.status_code == 200
    assert response.json()["status"]["code"] == "EMAIL_VERIFIED"


def test_me_requires_bearer_token():
    response = TestClient(app).get("/api/v1/auth/me")

    assert response.status_code == 401
