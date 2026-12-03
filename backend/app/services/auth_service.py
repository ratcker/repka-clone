"""Authentication and registration business logic."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repository import UserRecord, user_repository
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    LogoutResponse,
    RefreshRequest,
    RefreshResponse,
    RegisterRequest,
    UserBriefResponse,
)


def _token_expires_at(payload: dict[str, Any]) -> datetime:
    exp_raw = payload.get("exp")
    if isinstance(exp_raw, (int, float)):
        return datetime.fromtimestamp(exp_raw, tz=UTC)
    return datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


async def register_user(data: RegisterRequest, db: AsyncSession) -> UserRecord:
    """Регистрация нового пользователя."""
    if await user_repository.get_by_email(data.email, session=db):
        raise AppError(
            409,
            "EMAIL_ALREADY_EXISTS",
            "Пользователь с таким email уже зарегистрирован",
        )

    password_hash = await asyncio.to_thread(hash_password, data.password)

    try:
        user = await user_repository.create(
            email=data.email,
            password_hash=password_hash,
            display_name=data.displayName,
            session=db,
        )
        await db.commit()
        return user
    except IntegrityError as err:
        await db.rollback()
        raise AppError(
            409,
            "EMAIL_ALREADY_EXISTS",
            "Пользователь с таким email уже зарегистрирован",
        ) from err


async def login_user(data: LoginRequest, db: AsyncSession) -> LoginResponse:
    """Аутентификация пользователя по email и паролю."""
    user = await user_repository.get_by_email(data.email, session=db)
    target_hash = user.password_hash if user else DUMMY_PASSWORD_HASH

    is_valid_password = await asyncio.to_thread(verify_password, data.password, target_hash)
    if not user or not is_valid_password:
        raise AppError(
            401,
            "INVALID_CREDENTIALS",
            "Неверный адрес электронной почты или пароль",
        )

    if user.status != "active":
        raise AppError(
            403,
            "ACCOUNT_INACTIVE",
            "Учётная запись заблокирована или не активирована",
        )

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    return LoginResponse(
        accessToken=access_token,
        refreshToken=refresh_token,
        tokenType="Bearer",
        expiresIn=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserBriefResponse(
            id=user.id,
            displayName=user.display_name,
            avatarUrl=user.avatar_url,
        ),
    )


async def refresh_tokens(data: RefreshRequest, db: AsyncSession) -> RefreshResponse:
    """Обновление пары токенов по refresh-токену."""
    try:
        payload = decode_token(data.refreshToken)
    except (jwt.PyJWTError, ValueError) as err:
        raise AppError(401, "INVALID_TOKEN", "Недействительный или истёкший токен") from err

    if payload.get("type") != "refresh":
        raise AppError(401, "INVALID_TOKEN_TYPE", "Переданный токен не является refresh-токеном")

    jti = payload.get("jti")
    if not jti:
        raise AppError(401, "INVALID_TOKEN", "В токене отсутствует идентификатор jti")

    user_id_raw = payload.get("sub")
    if not user_id_raw:
        raise AppError(401, "INVALID_TOKEN", "В токене отсутствует идентификатор пользователя")

    try:
        user_id = UUID(user_id_raw)
    except ValueError as err:
        raise AppError(
            401, "INVALID_TOKEN", "Некорректный идентификатор пользователя в токене"
        ) from err

    user = await user_repository.get_by_id(user_id, session=db)
    if not user:
        raise AppError(401, "USER_NOT_FOUND", "Пользователь не найден")

    if user.status != "active":
        raise AppError(
            403,
            "ACCOUNT_INACTIVE",
            "Учётная запись заблокирована или не активирована",
        )

    revoked = await user_repository.revoke_token(
        str(jti),
        _token_expires_at(payload),
        session=db,
    )
    if not revoked:
        await db.rollback()
        raise AppError(401, "TOKEN_REVOKED", "Токен был отозван")

    await db.commit()
    new_access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)

    return RefreshResponse(
        accessToken=new_access_token,
        refreshToken=new_refresh_token,
        tokenType="Bearer",
        expiresIn=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def logout_user(data: LogoutRequest | None, db: AsyncSession) -> LogoutResponse:
    """Завершение пользовательской сессии с отзывом refresh-токена."""
    if data and data.refreshToken:
        try:
            payload = decode_token(data.refreshToken)
            jti = payload.get("jti")
            if payload.get("type") == "refresh" and jti:
                await user_repository.revoke_token(
                    str(jti),
                    _token_expires_at(payload),
                    session=db,
                )
                await db.commit()
        except (jwt.PyJWTError, ValueError):
            pass

    return LogoutResponse(
        success=True,
        message="Успешный выход из системы",
    )
