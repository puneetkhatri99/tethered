from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.features.auth.schemas import AuthUserResponse


@pytest.mark.parametrize(
    "avatar_url",
    [
        "https://cdn.example.com/avatar.png",
        "https://cdn.example.com/avatar.jpg",
        "https://cdn.example.com/avatar.jpeg",
        "https://cdn.example.com/avatar.webp",
        "http://localhost:3000/avatar.png",
        "/uploads/avatars/user-1.webp",
    ],
)
def test_auth_user_response_accepts_safe_avatar_urls(avatar_url):
    user = _user(avatar_url)

    response = AuthUserResponse.model_validate(user)

    assert response.avatar_url == avatar_url


@pytest.mark.parametrize(
    "avatar_url",
    [
        "javascript:alert(1)",
        "data:image/svg+xml,<svg onload=alert(1)>",
        "vbscript:msgbox(1)",
        "file:///etc/passwd",
        "blob:https://example.com/id",
        "https://example.com/avatar.svg",
        "https://example.com/<script>.png",
        "https://example.com/avatar .png",
        "/uploads/avatars/../avatar.png",
        "/untrusted/avatar.png",
    ],
)
def test_auth_user_response_rejects_unsafe_avatar_urls(avatar_url):
    user = _user(avatar_url)

    with pytest.raises(ValidationError):
        AuthUserResponse.model_validate(user)


def _user(avatar_url):
    return SimpleNamespace(
        id=uuid4(),
        email="puneet@example.com",
        display_name="Puneet",
        avatar_url=avatar_url,
        email_verified=True,
        active_partnership_id=None,
    )
