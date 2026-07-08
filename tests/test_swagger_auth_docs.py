from fastapi.testclient import TestClient

from app.main import app


def test_openapi_documents_bearer_auth_for_protected_routes():
    overrides = app.dependency_overrides.copy()
    app.dependency_overrides.clear()
    try:
        spec = TestClient(app).get("/openapi.json").json()
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(overrides)

    bearer = spec["components"]["securitySchemes"]["BearerAuth"]
    assert bearer["type"] == "http"
    assert bearer["scheme"] == "bearer"
    assert bearer["bearerFormat"] == "JWT"

    assert spec["paths"]["/api/v1/auth/login"]["post"].get("security") is None
    assert "/api/v1/auth/verify-otp" in spec["paths"]
    assert "/api/v1/auth/verify-email" not in spec["paths"]

    verify_otp = spec["paths"]["/api/v1/auth/verify-otp"]["post"]
    assert verify_otp["summary"] == "Verify signup OTP"
    verify_schema_ref = verify_otp["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    verify_schema = spec["components"]["schemas"][verify_schema_ref.rsplit("/", 1)[-1]]
    assert verify_schema["example"] == {"email": "user@example.com", "otp": "123456"}
    assert verify_otp["responses"]["200"]["content"]["application/json"]["example"]["status"]["code"] == "EMAIL_VERIFIED"

    protected = [
        ("get", "/api/v1/auth/me"),
        ("post", "/api/v1/auth/change-password"),
        ("get", "/api/v1/pairing-codes/current"),
        ("post", "/api/v1/pairing-codes/join"),
        ("post", "/api/v1/wallpapers"),
        ("get", "/api/v1/wallpapers/events"),
        ("delete", "/api/v1/wallpapers/{wallpaper_id}"),
    ]

    for method, path in protected:
        operation = spec["paths"][path][method]
        assert operation["security"] == [{"BearerAuth": []}]
        assert "401" in operation["responses"]
        assert "403" in operation["responses"]

    me_example = spec["paths"]["/api/v1/auth/me"]["get"]["responses"]["200"]["content"]["application/json"]["example"]
    assert me_example["status"]["code"] == "CURRENT_USER_FETCHED"

    wallpaper_events = spec["paths"]["/api/v1/wallpapers/events"]["get"]["responses"]["200"]["content"]["text/event-stream"]
    assert wallpaper_events["schema"]["type"] == "string"
    assert "wallpaper.snapshot" in wallpaper_events["example"]
