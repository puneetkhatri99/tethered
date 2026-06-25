from pathlib import PurePosixPath
import re
from urllib.parse import unquote, urlparse

from fastapi import Request


ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
TRUSTED_AVATAR_PATH_PREFIX = "/uploads/avatars/"
UNSAFE_AVATAR_SCHEMES = {"javascript", "data", "vbscript", "file", "blob"}
UNSAFE_AVATAR_CHARS = re.compile(r"[\x00-\x1f\x7f\s<>\"']")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_avatar_url(value: str | None) -> str | None:
    if value is None:
        return None

    avatar_url = value.strip()
    if not avatar_url:
        return None

    if avatar_url != value or UNSAFE_AVATAR_CHARS.search(avatar_url):
        raise ValueError("Avatar URL contains unsafe characters.")

    parsed = urlparse(avatar_url)
    scheme = parsed.scheme.lower()
    if scheme in UNSAFE_AVATAR_SCHEMES:
        raise ValueError("Avatar URL scheme is not allowed.")

    if avatar_url.startswith("/"):
        _validate_relative_avatar_path(avatar_url)
        return avatar_url

    if scheme == "https":
        _validate_image_extension(parsed.path)
        return avatar_url

    if scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
        _validate_image_extension(parsed.path)
        return avatar_url

    raise ValueError("Avatar URL must be an HTTPS image URL or trusted local avatar path.")


def request_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


def _validate_relative_avatar_path(value: str) -> None:
    if not value.startswith(TRUSTED_AVATAR_PATH_PREFIX):
        raise ValueError("Avatar path must be under trusted avatar uploads.")

    decoded_path = unquote(value)
    if decoded_path != value or ".." in PurePosixPath(decoded_path).parts:
        raise ValueError("Avatar path is not allowed.")

    _validate_image_extension(decoded_path)


def _validate_image_extension(path: str) -> None:
    suffix = PurePosixPath(unquote(path)).suffix.lower()
    if suffix not in ALLOWED_AVATAR_EXTENSIONS:
        raise ValueError("Avatar URL must point to a supported image type.")
