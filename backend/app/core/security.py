"""Security utilities: password hashing and JWT token handling."""

from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher()
# Один вызов Argon2 использует 64 МиБ. Ограничиваем параллельное хеширование.
_password_lock = Lock()
# Заранее посчитанный хеш для выравнивания времени ответа при входе несуществующего пользователя
DUMMY_PASSWORD_HASH = _hasher.hash("mentorproof-dummy-password-for-timing-protection")

ALGORITHM = "HS256"
TOKEN_TYPE = "Bearer"


def hash_password(password: str) -> str:
    """Хеширование пароля с использованием Argon2."""
    with _password_lock:
        return _hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Проверка совпадения сырого пароля с сохранённым хешем."""
    try:
        with _password_lock:
            return _hasher.verify(hashed_password, password)
    except (VerifyMismatchError, Argon2Error):
        return False


def create_token(
    subject: str | UUID,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    """Генерация JWT-токена с указанным типом и временем жизни."""
    now = datetime.now(UTC)
    expire = now + expires_delta
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "jti": uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(subject: str | UUID) -> str:
    """Выпуск короткоживущего access-токена."""
    return create_token(
        subject=subject,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(subject: str | UUID) -> str:
    """Выпуск долгоживущего refresh-токена."""
    return create_token(
        subject=subject,
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_token(token: str) -> dict[str, Any]:
    """Декодирование и валидация JWT-токена."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
