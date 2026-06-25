from datetime import datetime
from typing import Any
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SaveWallpaperRequest(BaseModel):
    wallpaper_id: UUID
    s3_bucket: str = Field(min_length=1, max_length=255)
    s3_key: str = Field(min_length=1, max_length=2048)
    image_url: str | None = Field(default=None, max_length=4096)
    thumbnail_s3_key: str | None = Field(default=None, max_length=2048)
    thumbnail_url: str | None = Field(default=None, max_length=4096)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    source_type: Literal["gallery", "camera", "solid_color", "generated", "edited"]
    background_color: str | None = Field(default=None, max_length=64)
    edit_data: dict[str, Any] | None = None
    client_version: int = Field(ge=0)

    @field_validator("s3_bucket", "s3_key")
    @classmethod
    def strip_required_strings(cls, value: str) -> str:
        return value.strip()

    @field_validator("source_type", mode="before")
    @classmethod
    def strip_source_type(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value

    @field_validator("image_url", "thumbnail_s3_key", "thumbnail_url", "background_color")
    @classmethod
    def strip_optional_strings(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class WallpaperResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pair_id: UUID
    image_url: str | None = None
    thumbnail_url: str | None = None
    status: str
    version: int
    metadata: dict[str, Any]
    updated_at: datetime
    deleted_at: datetime | None = None


class SaveWallpaperResponse(BaseModel):
    wallpaper: WallpaperResponse


class DeleteWallpaperResponse(BaseModel):
    wallpaper_id: UUID
    version: int
    deleted: bool = True
