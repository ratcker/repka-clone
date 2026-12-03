"""Тесты API профилей: личный профиль, редактирование и публичная карточка."""

from uuid import uuid4


def test_get_my_profile_without_token(client):
    response = client.get("/api/v1/users/me/profile")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_get_my_profile_success(client):
    user_data = {
        "email": "profile@example.com",
        "password": "StrongPass123",
        "displayName": "Profile User",
        "acceptedTerms": True,
    }

    # Регистрируем пользователя
    client.post("/api/v1/auth/register", json=user_data)

    # Получаем access-токен
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    # Запрашиваем личный профиль
    response = client.get(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["displayName"] == "Profile User"
    assert "userId" in data
    assert "avatarUrl" in data
    assert "bio" in data
    assert "location" in data


def test_update_my_profile_success(client):
    user_data = {
        "email": "update@example.com",
        "password": "StrongPass123",
        "displayName": "Old Name",
        "acceptedTerms": True,
    }

    # Регистрируем пользователя
    client.post("/api/v1/auth/register", json=user_data)

    # Получаем токен
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Обновляем профиль
    response = client.patch(
        "/api/v1/users/me/profile",
        headers=headers,
        json={
            "displayName": "New Name",
            "avatarUrl": "https://example.com/avatar.png",
            "bio": "I am a test user",
            "location": "Paris",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["displayName"] == "New Name"
    assert data["avatarUrl"] == "https://example.com/avatar.png"
    assert data["bio"] == "I am a test user"
    assert data["location"] == "Paris"
    assert "updatedAt" in data


def test_update_my_profile_without_token(client):
    response = client.patch(
        "/api/v1/users/me/profile",
        json={
            "displayName": "Hacker",
            "bio": "Unauthorized update",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_get_public_profile_success(client):
    user_data = {
        "email": "public@example.com",
        "password": "StrongPass123",
        "displayName": "Public User",
        "acceptedTerms": True,
    }

    # Регистрируем пользователя
    register_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    user_id = register_response.json()["user"]["id"]

    # Получаем публичный профиль без токена
    response = client.get(f"/api/v1/users/{user_id}")

    assert response.status_code == 200

    data = response.json()
    assert data["userId"] == user_id
    assert data["displayName"] == "Public User"

    # Проверяем, что приватные данные не раскрываются
    assert "email" not in data
    assert "password" not in data
    assert "password_hash" not in data
    assert "role" not in data
    assert "status" not in data


def test_get_public_profile_not_found(client):
    unknown_user_id = uuid4()

    response = client.get(f"/api/v1/users/{unknown_user_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


def test_update_my_profile_empty_data(client):
    user_data = {
        "email": "emptyupdate@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "EMPTY_PROFILE_UPDATE"


def test_update_my_profile_empty_display_name(client):
    user_data = {
        "email": "emptyname@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"displayName": ""},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_my_profile_partial(client):
    user_data = {
        "email": "partial@example.com",
        "password": "StrongPass123",
        "displayName": "Original Name",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Меняем только описание
    response = client.patch(
        "/api/v1/users/me/profile",
        headers=headers,
        json={"bio": "New description"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["bio"] == "New description"
    assert data["displayName"] == "Original Name"
    assert data["avatarUrl"] is None
    assert data["location"] is None


def test_update_my_profile_bio_too_long(client):
    user_data = {
        "email": "longbio@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"bio": "A" * 501},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_my_profile_display_name_too_long(client):
    user_data = {
        "email": "longname@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"displayName": "A" * 51},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_my_profile_forbidden_field(client):
    user_data = {
        "email": "forbidden@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"role": "admin"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_my_profile_invalid_avatar_url(client):
    user_data = {
        "email": "badavatar@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": user_data["email"], "password": user_data["password"]},
    )
    access_token = login_response.json()["accessToken"]

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"avatarUrl": "not-a-valid-url"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_get_public_profile_invalid_uuid(client):
    response = client.get("/api/v1/users/not-a-uuid")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_route_returns_unified_error_format(client):
    response = client.get("/api/v1/unknown-endpoint")

    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "NOT_FOUND"
    assert "requestId" in data["error"]
