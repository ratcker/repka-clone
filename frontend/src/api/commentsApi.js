import { apiRequest } from "./client.js";

// Получить комментарии публикации
export async function getPostComments(postId) {
  const data = await apiRequest(
    `/posts/${postId}/comments`,
    { skipAuth: true }
  );

  return Array.isArray(data) ? data : data?.items || [];
}

// Добавить комментарий или ответ
export function createComment(postId, { content, parentId = null }) {
  const body = { content };

  if (parentId) {
    body.parentId = parentId;
  }

  return apiRequest(`/posts/${postId}/comments`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// Удалить собственный комментарий
export function deleteComment(commentId) {
  return apiRequest(`/comments/${commentId}`, {
    method: "DELETE",
  });
}

// Поставить реакцию «Полезно»
export function addCommentReaction(commentId) {
  return apiRequest(`/comments/${commentId}/reactions`, {
    method: "POST",
  });
}

// Убрать реакцию «Полезно»
export function removeCommentReaction(commentId) {
  return apiRequest(`/comments/${commentId}/reactions`, {
    method: "DELETE",
  });
}
