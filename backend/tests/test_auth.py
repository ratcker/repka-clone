"""Тесты API авторизации: регистрация, вход, /me, refresh и logout."""


def test_register_success(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "tester@example.com",
            "password": "StrongPass123",
            "displayName": "Test User",
            "acceptedTerms": True,
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert "user" in data
    assert data["user"]["email"] == "tester@example.com"
    assert data["user"]["displayName"] == "Test User"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


def test_register_duplicate_email(client):
    user_data = {
        "email": "tester@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_login_success(client):
    user_data = {
        "email": "login@example.com",
        "password": "StrongPass123",
        "displayName": "Login User",
        "acceptedTerms": True,
    }

    client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "accessToken" in data
    assert "refreshToken" in data
    assert data["tokenType"] == "Bearer"
    assert data["expiresIn"] == 900
    assert data["user"]["displayName"] == "Login User"


def test_login_wrong_password(client):
    user_data = {
        "email": "wrongpass@example.com",
        "password": "StrongPass123",
        "displayName": "Test User",
        "acceptedTerms": True,
    }

    # Сначала регистрируем пользователя
    client.post(
        "/api/v1/auth/register",
        json=user_data,
    )

    # Затем пытаемся войти с неправильным паролем
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user_data["email"],
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_get_me_without_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_get_me_success(client):
    user_data = {
        "email": "me@example.com",
        "password": "StrongPass123",
        "displayName": "My Test User",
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

    # Запрашиваем данные текущего пользователя
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["email"] == user_data["email"]
    assert data["displayName"] == "My Test User"
    assert "password" not in data
    assert "password_hash" not in data


def test_refresh_success(client):
    user_data = {
        "email": "refresh@example.com",
        "password": "StrongPass123",
        "displayName": "Refresh User",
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

    refresh_token = login_response.json()["refreshToken"]

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": refresh_token},
    )

    assert response.status_code == 200

    data = response.json()
    assert "accessToken" in data
    assert "refreshToken" in data
    assert data["tokenType"] == "Bearer"
    assert data["expiresIn"] == 900


def test_refresh_invalid_token(client):
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": "invalid-token"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


def test_logout_success(client):
    response = client.post(
        "/api/v1/auth/logout",
        json={},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Успешный выход из системы"


def test_logout_revokes_refresh_token(client):
    user_data = {
        "email": "logout-revoke@example.com",
        "password": "StrongPass123",
        "displayName": "Logout User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": user_data["email"], "password": user_data["password"]},
    )
    refresh_token = login_response.json()["refreshToken"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refreshToken": refresh_token},
    )
    assert logout_response.status_code == 200

    refresh_after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": refresh_token},
    )
    assert refresh_after_logout.status_code == 401
    assert refresh_after_logout.json()["error"]["code"] == "TOKEN_REVOKED"


def test_refresh_rotates_and_revokes_old_token(client):
    user_data = {
        "email": "rotate@example.com",
        "password": "StrongPass123",
        "displayName": "Rotate User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": user_data["email"], "password": user_data["password"]},
    )
    old_refresh = login_response.json()["refreshToken"]

    first_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": old_refresh},
    )
    assert first_refresh.status_code == 200

    reuse_old_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": old_refresh},
    )
    assert reuse_old_refresh.status_code == 401
    assert reuse_old_refresh.json()["error"]["code"] == "TOKEN_REVOKED"


def test_token_type_mismatch_rejected(client):
    user_data = {
        "email": "tokentype@example.com",
        "password": "StrongPass123",
        "displayName": "Token Type User",
        "acceptedTerms": True,
    }

    client.post("/api/v1/auth/register", json=user_data)
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": user_data["email"], "password": user_data["password"]},
    )
    access_token = login_response.json()["accessToken"]
    refresh_token = login_response.json()["refreshToken"]

    me_with_refresh = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert me_with_refresh.status_code == 401
    assert me_with_refresh.json()["error"]["code"] == "INVALID_TOKEN_TYPE"

    refresh_with_access = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": access_token},
    )
    assert refresh_with_access.status_code == 401
    assert refresh_with_access.json()["error"]["code"] == "INVALID_TOKEN_TYPE"
