import { apiRequest } from "./client";

// Получить список категорий (хабов)
export function getCategories() {
  return apiRequest("/categories", { skipAuth: true });
}

// Получить список навыков
export function getSkills({
  query = "",
  categoryId = "",
  limit = 100,
} = {}) {
  const params = new URLSearchParams({ limit: String(limit) });

  if (query.trim()) params.set("query", query.trim());
  if (categoryId) params.set("categoryId", categoryId);

  return apiRequest(`/skills?${params}`, { skipAuth: true });
}

// Получить список публикаций
export function getPosts({
  categoryId = "",
  skillId = "",
  search = "",
  cursor = "",
  limit = 6,
} = {}) {
  const params = new URLSearchParams({ limit: String(limit) });

  if (categoryId) params.set("categoryId", categoryId);
  if (skillId) params.set("skillId", skillId);
  if (search.trim()) params.set("search", search.trim());
  if (cursor) params.set("cursor", cursor);

  return apiRequest(`/posts?${params}`, { skipAuth: true });
}

// Получить публикацию по ID
export function getPost(postId) {
  return apiRequest(`/posts/${postId}`, { skipAuth: true });
}

// Создать новую публикацию
export function createPost(post) {
  return apiRequest("/posts", {
    method: "POST",
    body: JSON.stringify(post),
  });
}
