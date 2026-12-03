import "./SessionCard.css";

function getParticipantName(session, currentUserId) {
  if (session.otherParticipant?.displayName) {
    return session.otherParticipant.displayName;
  }
  if (currentUserId && session.mentor?.id && String(session.mentor.id) === String(currentUserId)) {
    return session.student?.displayName || "Ученик";
  }
  if (currentUserId && session.student?.id && String(session.student.id) === String(currentUserId)) {
    return session.mentor?.displayName || "Ментор";
  }
  return session.mentor?.displayName || session.student?.displayName || session.mentorName || session.learnerName || "Участник";
}

function SessionCard({ actions, currentUserId, session, statusLabel }) {
  const date = session.startsAt || session.startTime || session.createdAt;
  const formattedDate = date
    ? new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium", timeStyle: "short" }).format(new Date(date))
    : "Время уточняется";
  const skillName = session.skill?.name || session.skillName || "Навык не указан";
  const participant = getParticipantName(session, currentUserId);

  return (
    <article className="lesson-card">
      <div className="lesson-card__top">
        <span className={`lesson-card__status lesson-card__status--${session.status}`}>{statusLabel}</span>
        <time dateTime={date}>{formattedDate}</time>
      </div>
      <h2>{session.topic}</h2>
      <p>{skillName} · {participant}</p>
      {actions && <div className="lesson-card__actions">{actions}</div>}
    </article>
  );
}

export default SessionCard;
