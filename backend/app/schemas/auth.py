"""Schemas for authentication and registration."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    displayName: str = Field(min_length=1, max_length=50)
    acceptedTerms: bool

    @field_validator("acceptedTerms")
    @classmethod
    def terms_must_be_accepted(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Необходимо принять условия")
        return value


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    displayName: str
    avatarUrl: str | None = None
    role: str = "user"
    status: str
    createdAt: datetime


CurrentUserResponse = UserResponse


class RegisterResponse(BaseModel):
    user: UserResponse


class UserBriefResponse(BaseModel):
    id: UUID
    displayName: str
    avatarUrl: str | None = None


class LoginRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: str = "Bearer"
    expiresIn: int = 900
    user: UserBriefResponse


class RefreshRequest(BaseModel):
    refreshToken: str


class RefreshResponse(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: str = "Bearer"
    expiresIn: int = 900


class LogoutRequest(BaseModel):
    refreshToken: str | None = None


class LogoutResponse(BaseModel):
    success: bool = True
    message: str = "Успешный выход из системы"
