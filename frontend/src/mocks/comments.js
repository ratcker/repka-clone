const commentsByPost = {
  "post-ux-interview": [
    { id: "comment-ux-1", authorId: "user-maria", authorName: "Мария Орехова", initials: "МО", createdAt: "2026-11-18T15:20:00+03:00", text: "Начинаю с нейтрального разговора и напоминаю, что здесь нет правильных ответов. Это хорошо снимает напряжение.", reactionsCount: 8, isReacted: false },
    { id: "comment-ux-2", authorId: "user-roman", authorName: "Роман Белый", initials: "РБ", createdAt: "2026-11-18T16:05:00+03:00", text: "Помогает заранее проговорить структуру интервью и попросить человека вслух объяснять ход мыслей.", reactionsCount: 4, isReacted: true },
  ],
};

export function getMockComments(postId) {
  return (commentsByPost[postId] || []).map((comment) => ({ ...comment }));
}

export function toggleMockReaction(postId, commentId) {
  const comment = commentsByPost[postId]?.find((item) => item.id === commentId);
  if (!comment) return null;
  comment.isReacted = !comment.isReacted;
  comment.reactionsCount += comment.isReacted ? 1 : -1;
  return { ...comment };
}
