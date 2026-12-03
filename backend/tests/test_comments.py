import asyncio
from uuid import UUID, uuid4

import pytest

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.category import Category
from app.repositories.comment_repository import comment_repository
from app.repositories.post_repository import post_repository
from app.repositories.user_repository import user_repository


@pytest.fixture
def comment_api(client):
    async def seed():
        category = Category(id=uuid4(), name="Программирование")
        async with AsyncSessionLocal() as session:
            author = await user_repository.create(
                "member@example.com", "unused", "Участник", session=session
            )
            other = await user_repository.create(
                "other@example.com", "unused", "Другой", session=session
            )
            session.add(category)
            await session.flush()
            post = await post_repository.create(
                author.id, category.id, None, "Пост", "Текст", session=session
            )
            await session.commit()
        return author, other, post

    author, other, post = asyncio.run(seed())
    headers = {"Authorization": f"Bearer {create_access_token(author.id)}"}
    other_headers = {"Authorization": f"Bearer {create_access_token(other.id)}"}
    url = f"/api/v1/posts/{post.id}/comments"
    return client, url, headers, other_headers, author.id


def test_list_comments_preserves_deleted_ancestors_only_while_they_have_live_replies(comment_api):
    client, url, headers, _, author_id = comment_api

    def add_comment(content, parent_id=None):
        response = client.post(
            url, headers=headers, json={"content": content, "parentId": parent_id}
        )
        assert response.status_code == 201
        return response.json()["id"]

    def delete_comment(comment_id):
        response = client.delete(f"/api/v1/comments/{comment_id}", headers=headers)
        assert response.status_code == 204

    parent_id = add_comment("Удалённый текст")
    middle_id = add_comment("Удалённый ответ", parent_id)
    reply_id = add_comment("Живой ответ", middle_id)
    leaf_id = add_comment("Удалённый без ответов")
    delete_comment(parent_id)
    delete_comment(middle_id)
    delete_comment(leaf_id)

    async def get_stored():
        async with AsyncSessionLocal() as session:
            return await comment_repository.get_by_id(UUID(parent_id), session=session)

    stored = asyncio.run(get_stored())
    assert stored is not None
    assert stored.status == "deleted"
    assert stored.updated_at >= stored.created_at
    response = client.get(url)
    assert response.status_code == 200
    parent, middle, reply = response.json()["items"]
    for expected_id, item in [(parent_id, parent), (middle_id, middle)]:
        assert item["id"] == expected_id
        assert item["status"] == "deleted"
        assert item["author"] is None
        assert item["content"] is None
    assert middle["parentId"] == parent_id
    assert reply["id"] == reply_id
    assert reply["parentId"] == middle_id
    assert reply["status"] == "published"
    assert reply["author"]["id"] == str(author_id)
    assert reply["content"] == "Живой ответ"
    assert client.get("/api/v1/posts").json()["items"][0]["commentsCount"] == 1

    delete_comment(reply_id)
    assert client.get(url).json()["items"] == []
    assert client.get("/api/v1/posts").json()["items"][0]["commentsCount"] == 0


def test_comment_deletion_requires_author_and_cannot_be_repeated(comment_api):
    client, url, headers, other_headers, _ = comment_api
    response = client.post(url, headers=headers, json={"content": "Комментарий"})
    assert response.status_code == 201
    comment_id = response.json()["id"]
    delete_url = f"/api/v1/comments/{comment_id}"

    assert client.delete(delete_url, headers=other_headers).status_code == 403
    assert client.get(url).json()["items"][0]["status"] == "published"
    assert client.delete(delete_url, headers=headers).status_code == 204
    assert client.delete(delete_url, headers=headers).status_code == 404
    response = client.post(url, headers=headers, json={"content": "Ответ", "parentId": comment_id})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PARENT_COMMENT_NOT_FOUND"


def test_update_comment_requires_author(comment_api):
    client, url, headers, other_headers, _ = comment_api
    response = client.post(url, headers=headers, json={"content": "Исходный текст"})
    assert response.status_code == 201
    comment_id = response.json()["id"]

    patch_url = f"/api/v1/comments/{comment_id}"
    assert (
        client.patch(patch_url, headers=other_headers, json={"content": "Чужой"}).status_code == 403
    )
    updated = client.patch(patch_url, headers=headers, json={"content": "Обновлённый текст"})
    assert updated.status_code == 200
    assert updated.json()["content"] == "Обновлённый текст"
