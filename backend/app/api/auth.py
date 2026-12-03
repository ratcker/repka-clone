"""Authentication endpoints."""

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.repositories.user_repository import UserRecord
from app.schemas.auth import (
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    LogoutResponse,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
    RegisterResponse,
    UserResponse,
)
from app.services.auth_service import (
    login_user,
    logout_user,
    refresh_tokens,
    register_user,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Регистрация нового пользователя."""
    user = await register_user(data, db)
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "displayName": user.display_name,
            "avatarUrl": user.avatar_url,
            "role": user.role,
            "status": user.status,
            "createdAt": user.created_at,
        }
    }


@router.post("/login", response_model=LoginResponse, status_code=200)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Вход пользователя в систему с получением JWT-токенов."""
    return await login_user(data, db)


@router.post("/refresh", response_model=RefreshResponse, status_code=200)
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Обновление access-токена по валидному refresh-токену."""
    return await refresh_tokens(data, db)


@router.post("/logout", response_model=LogoutResponse, status_code=200)
async def logout(
    data: LogoutRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Завершение текущей сессии пользователя."""
    return await logout_user(data, db)


@router.get("/me", response_model=CurrentUserResponse, status_code=200)
async def get_me(current_user: UserRecord = Depends(get_current_user)) -> CurrentUserResponse:
    """Получение профиля текущего аутентифицированного пользователя."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        displayName=current_user.display_name,
        avatarUrl=current_user.avatar_url,
        role=current_user.role,
        status=current_user.status,
        createdAt=current_user.created_at,
    )
