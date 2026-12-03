import "./SkillMetricCard.css";

function pluralize(count, forms) {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return forms[0];
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return forms[1];
  return forms[2];
}

function SkillMetricCard({ skill }) {
  const hasStats = skill.completedSessionsCount !== undefined || skill.reviewsCount !== undefined;
  const scoreTone = skill.averageScore <= 2 ? "low" : skill.averageScore <= 4.5 ? "medium" : "high";
  const sessionsCount = skill.completedSessionsCount || 0;
  const learnersCount = skill.uniqueLearnersCount || 0;
  const reviewsCount = skill.reviewsCount || 0;

  return (
    <article className="skill-metric-card">
      <div className="skill-metric-card__main">
        <strong>{skill.name}</strong>
        {skill.averageScore === null ? (
          <span className="no-rating">Пока нет оценок</span>
        ) : (
          <span className={`rating-value skill-metric-card__rating skill-metric-card__rating--${scoreTone}`}><b>{skill.averageScore.toFixed(1)}</b> / 5</span>
        )}
        {hasStats && (
          <small className="skill-metric-card__stats">
            {sessionsCount} {pluralize(sessionsCount, ["занятие", "занятия", "занятий"])} ·{" "}
            {learnersCount} {pluralize(learnersCount, ["ученик", "ученика", "учеников"])} ·{" "}
            {reviewsCount} {pluralize(reviewsCount, ["отзыв", "отзыва", "отзывов"])}
          </small>
        )}
      </div>
      {skill.isExpertVerified && <span className="verified-skill">Подтверждено экспертом</span>}
    </article>
  );
}

export default SkillMetricCard;
