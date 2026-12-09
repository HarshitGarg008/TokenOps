from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
)

from app.schemas.user import UserResponse


class RegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(
        min_length=2,
        max_length=150,
    )

    email: EmailStr

    password: SecretStr = Field(
        min_length=12,
        max_length=128,
    )

    organization_name: str = Field(
        min_length=2,
        max_length=150,
    )


class LoginRequest(BaseModel):
    email: EmailStr

    password: SecretStr = Field(
        min_length=1,
        max_length=128,
    )


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RegisterResponse(BaseModel):
    user: UserResponse
    organization_id: UUID
    organization_name: str
    role: str


class RefreshRequest(BaseModel):
    refresh_token: SecretStr = Field(
        min_length=32,
        max_length=256,
    )


class SessionResponse(BaseModel):
    id: UUID
    user_agent: str | None
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime
    revoked_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
