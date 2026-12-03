export const mockSessions = [
  {
    id: "session-ux-proposed",
    topic: "Разбор UX-интервью",
    skillName: "UX-исследования",
    mentorName: "Ксения Миронова",
    status: "proposed",
    startsAt: "2026-11-21T16:00:00+03:00",
    createdAt: "2026-11-18T12:00:00+03:00",
  },
  {
    id: "session-js-agreed",
    topic: "Практика JavaScript: замыкания",
    skillName: "JavaScript",
    learnerName: "Роман Белый",
    status: "agreed",
    startsAt: "2026-11-20T19:00:00+03:00",
    createdAt: "2026-11-17T12:00:00+03:00",
  },
  {
    id: "session-sql-progress",
    topic: "SQL: JOIN и группировки",
    skillName: "SQL",
    learnerName: "Алина Соколова",
    status: "in_progress",
    startTime: "2026-11-18T18:00:00+03:00",
    createdAt: "2026-11-16T12:00:00+03:00",
  },
  {
    id: "session-english-completed",
    topic: "Разговорная практика английского",
    skillName: "Разговорный английский",
    mentorName: "Дарья Котова",
    status: "completed",
    endTime: "2026-11-17T17:30:00+03:00",
    createdAt: "2026-11-12T12:00:00+03:00",
  },
  {
    id: "session-python-review",
    topic: "Основы Python для аналитики",
    skillName: "Python",
    mentorName: "Михаил Орлов",
    status: "under_review",
    createdAt: "2026-11-10T12:00:00+03:00",
  },
];

export function filterMockSessions({ role, status }) {
  const roleField = role === "mentor" ? "learnerName" : role === "learner" ? "mentorName" : null;
  return mockSessions
    .filter((session) => !status || status === "all" || session.status === status)
    .filter((session) => !roleField || Boolean(session[roleField]));
}
