import { apiRequest } from "./client.js";

// Получение списка диалогов
export async function getConversations() {
  const data = await apiRequest("/conversations");

  return Array.isArray(data)
    ? data
    : data?.items || data?.conversations || [];
}

// Получение сообщений конкретного диалога с курсорной пагинацией
export async function getMessages(conversationId, { limit = 50, cursor = null } = {}) {
  const params = new URLSearchParams();
  if (limit) params.set("limit", String(limit));
  if (cursor) params.set("cursor", String(cursor));

  const query = params.toString();
  const data = await apiRequest(
    `/conversations/${conversationId}/messages${query ? `?${query}` : ""}`
  );

  const items = Array.isArray(data)
    ? data
    : data?.items || data?.messages || [];

  return {
    items,
    page: data?.page || { limit, nextCursor: null },
  };
}

// Отправка сообщения
export function sendMessage(conversationId, payload) {
  return apiRequest(
    `/conversations/${conversationId}/messages`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

// Отметка сообщений о прочтении
export function markConversationAsRead(conversationId) {
  return apiRequest(
    `/conversations/${conversationId}/read`,
    {
      method: "POST",
    }
  );
}

// Получение списка приглашений (incoming | outgoing)
export async function getInvitations(direction = "incoming") {
  const params = new URLSearchParams({ direction });
  const data = await apiRequest(`/conversations/invitations?${params.toString()}`);

  return Array.isArray(data) ? data : data?.items || [];
}

// Отправка приглашения в личную переписку
export function sendConversationInvitation(payload) {
  return apiRequest("/conversations/invitations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// Принятие приглашения
export function acceptInvitation(invitationId) {
  return apiRequest(`/conversations/invitations/${invitationId}/accept`, {
    method: "POST",
  });
}

// Отклонение приглашения
export function rejectInvitation(invitationId) {
  return apiRequest(`/conversations/invitations/${invitationId}/reject`, {
    method: "POST",
  });
}
