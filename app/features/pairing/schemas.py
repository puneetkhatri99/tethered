from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CurrentPairingCodeResponse(BaseModel):
    pairing_code: str
    paired: bool
    pair_id: UUID | None = None


class JoinPairingCodeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=32)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class JoinPairingCodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pair_id: UUID
