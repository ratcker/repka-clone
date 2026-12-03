"""Тесты API приватных диалогов, приглашений и сообщений."""

from uuid import uuid4


def _create_user(client, email: str, display_name: str):
    """Регистрирует пользователя и получает токен авторизации."""
    user_data = {
        "email": email,
        "password": "StrongPass123",
        "displayName": display_name,
        "acceptedTerms": True,
    }

    register_response = client.post(
        "/api/v1/auth/register",
        json=user_data,
    )
    assert register_response.status_code == 201

    user_id = register_response.json()["user"]["id"]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": user_data["password"],
        },
    )
    assert login_response.status_code == 200

    access_token = login_response.json()["accessToken"]

    return {
        "id": user_id,
        "headers": {"Authorization": f"Bearer {access_token}"},
    }


def _create_conversation(client):
    """Создаёт двух пользователей и открывает между ними диалог."""
    sender = _create_user(client, "sender@example.com", "Sender")
    recipient = _create_user(client, "recipient@example.com", "Recipient")

    invitation_response = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    )
    assert invitation_response.status_code == 201

    invitation_id = invitation_response.json()["id"]

    accept_response = client.post(
        f"/api/v1/conversations/invitations/{invitation_id}/accept",
        headers=recipient["headers"],
    )
    assert accept_response.status_code == 200

    conversation_id = accept_response.json()["conversationId"]

    return sender, recipient, conversation_id


def test_create_and_list_invitations(client):
    sender = _create_user(client, "sender@example.com", "Sender")
    recipient = _create_user(client, "recipient@example.com", "Recipient")

    response = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    )

    assert response.status_code == 201
    invitation = response.json()
    assert invitation["senderId"] == sender["id"]
    assert invitation["recipientId"] == recipient["id"]
    assert invitation["status"] == "pending"

    incoming = client.get(
        "/api/v1/conversations/invitations",
        headers=recipient["headers"],
    )
    outgoing = client.get(
        "/api/v1/conversations/invitations?direction=outgoing",
        headers=sender["headers"],
    )

    assert incoming.status_code == 200
    assert outgoing.status_code == 200
    assert len(incoming.json()) == 1
    assert len(outgoing.json()) == 1


def test_create_invitation_validation(client):
    sender = _create_user(client, "sender@example.com", "Sender")
    recipient = _create_user(client, "recipient@example.com", "Recipient")

    self_invitation = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": sender["id"]},
        headers=sender["headers"],
    )
    assert self_invitation.status_code == 400
    assert self_invitation.json()["error"]["code"] == "INVITATION_TO_SELF"

    unknown_user = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": str(uuid4())},
        headers=sender["headers"],
    )
    assert unknown_user.status_code == 404
    assert unknown_user.json()["error"]["code"] == "RECIPIENT_NOT_FOUND"

    first_invitation = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    )
    assert first_invitation.status_code == 201

    duplicate_invitation = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": sender["id"]},
        headers=recipient["headers"],
    )
    assert duplicate_invitation.status_code == 409
    assert duplicate_invitation.json()["error"]["code"] == ("INVITATION_ALREADY_PENDING")


def test_accept_invitation_and_create_conversation(client):
    sender = _create_user(client, "sender@example.com", "Sender")
    recipient = _create_user(client, "recipient@example.com", "Recipient")
    outsider = _create_user(client, "outsider@example.com", "Outsider")

    invitation = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    ).json()

    response = client.post(
        f"/api/v1/conversations/invitations/{invitation['id']}/accept",
        headers=recipient["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    assert "conversationId" in response.json()

    conversation_id = response.json()["conversationId"]

    sender_conversations = client.get(
        "/api/v1/conversations",
        headers=sender["headers"],
    )
    recipient_conversations = client.get(
        "/api/v1/conversations",
        headers=recipient["headers"],
    )

    assert sender_conversations.status_code == 200
    assert recipient_conversations.status_code == 200
    assert len(sender_conversations.json()["items"]) == 1
    assert len(recipient_conversations.json()["items"]) == 1

    details = client.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=sender["headers"],
    )
    assert details.status_code == 200
    assert details.json()["participant"]["id"] == recipient["id"]

    outsider_response = client.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=outsider["headers"],
    )
    assert outsider_response.status_code == 403

    duplicate = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONVERSATION_ALREADY_EXISTS"


def test_reject_invitation_and_forbid_foreign_actions(client):
    sender = _create_user(client, "sender@example.com", "Sender")
    recipient = _create_user(client, "recipient@example.com", "Recipient")
    outsider = _create_user(client, "outsider@example.com", "Outsider")

    invitation = client.post(
        "/api/v1/conversations/invitations",
        json={"recipientId": recipient["id"]},
        headers=sender["headers"],
    ).json()

    invitation_id = invitation["id"]

    foreign_accept = client.post(
        f"/api/v1/conversations/invitations/{invitation_id}/accept",
        headers=outsider["headers"],
    )
    assert foreign_accept.status_code == 403

    foreign_reject = client.post(
        f"/api/v1/conversations/invitations/{invitation_id}/reject",
        headers=outsider["headers"],
    )
    assert foreign_reject.status_code == 403

    reject_response = client.post(
        f"/api/v1/conversations/invitations/{invitation_id}/reject",
        headers=recipient["headers"],
    )

    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "rejected"


def test_send_messages_and_mark_as_read(client):
    sender, recipient, conversation_id = _create_conversation(client)

    send_response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"text": "  Hello!  "},
        headers=sender["headers"],
    )

    assert send_response.status_code == 201
    assert send_response.json()["text"] == "Hello!"

    messages = client.get(
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=recipient["headers"],
    )

    assert messages.status_code == 200
    assert len(messages.json()["items"]) == 1
    assert messages.json()["items"][0]["text"] == "Hello!"

    conversations = client.get(
        "/api/v1/conversations",
        headers=recipient["headers"],
    )
    assert conversations.json()["items"][0]["unreadCount"] == 1

    read_response = client.post(
        f"/api/v1/conversations/{conversation_id}/read",
        headers=recipient["headers"],
    )

    assert read_response.status_code == 200
    assert read_response.json()["success"] is True

    conversations_after_read = client.get(
        "/api/v1/conversations",
        headers=recipient["headers"],
    )
    assert conversations_after_read.json()["items"][0]["unreadCount"] == 0


def test_empty_message_validation(client):
    sender, _, conversation_id = _create_conversation(client)

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"text": "   "},
        headers=sender["headers"],
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_private_conversation_access_and_invalid_cursor(client):
    sender, _, conversation_id = _create_conversation(client)
    outsider = _create_user(client, "outsider@example.com", "Outsider")

    messages_response = client.get(
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=outsider["headers"],
    )
    assert messages_response.status_code == 403

    send_response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"text": "Unauthorized message"},
        headers=outsider["headers"],
    )
    assert send_response.status_code == 403

    read_response = client.post(
        f"/api/v1/conversations/{conversation_id}/read",
        headers=outsider["headers"],
    )
    assert read_response.status_code == 403

    invalid_cursor = client.get(
        f"/api/v1/conversations/{conversation_id}/messages",
        params={"cursor": str(uuid4())},
        headers=sender["headers"],
    )
    assert invalid_cursor.status_code == 404
    assert invalid_cursor.json()["error"]["code"] == "MESSAGE_CURSOR_NOT_FOUND"


def test_conversations_require_authentication(client):
    response = client.get("/api/v1/conversations")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
