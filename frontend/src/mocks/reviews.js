const mockReviews = [
  {
    id: "review-ux-1",
    sessionId: "session-ux-proposed",
    mentorId: "demo-user",
    learnerId: "user-maria",
    learnerName: "Мария Орехова",
    skillName: "UX-исследования",
    sessionEndedAt: "2026-11-17T17:30:00+03:00",
    knowledgeScore: 5,
    communicationScore: 5,
    effectivenessScore: 4,
    comment: "Ксения подробно разобрала мои вопросы и дала понятный план следующей практики.",
  },
];

export function getMockUserReviews() {
  return [...mockReviews];
}

export function getMockSessionReview(sessionId) {
  return mockReviews.find((review) => review.sessionId === sessionId) || null;
}

export function saveMockSessionReview(session, payload) {
  const review = {
    id: `demo-review-${Date.now()}`,
    sessionId: session.id,
    mentorId: session.mentorId || "demo-user",
    learnerName: "Вы",
    skillName: session.skill?.name || session.skillName || "Навык не указан",
    sessionEndedAt: session.endTime || new Date().toISOString(),
    ...payload,
  };
  mockReviews.push(review);
  return review;
}
