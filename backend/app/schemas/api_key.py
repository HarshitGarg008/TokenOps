## We have two response schemas for security:
## APIKeyCreated returns the original secret only during creation.
## APIKeyResponse returns metadata without the original key or its hash.

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class APIKeyCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(
        min_length=2,
        max_length=150,
    )

    team_id: UUID | None = None


class APIKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    team_id: UUID | None
    name: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    revoked_at: datetime | None


class APIKeyCreated(APIKeyResponse):
    api_key: str
