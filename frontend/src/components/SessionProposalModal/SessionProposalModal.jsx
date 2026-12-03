import { useEffect, useState } from "react";
import { getPublicProfile } from "../../api/client.js";
import { getCategories, getSkills } from "../../api/postsApi.js";
import { createSession } from "../../api/sessionsApi.js";
import "./SessionProposalModal.css";

function SessionProposalModal({
  mentorId,
  mentorDisplayName = "",
  initialSkillId = "",
  onClose,
  onCreated,
}) {
  const [categories, setCategories] = useState([]);
  const [categoryId, setCategoryId] = useState("");
  const [skills, setSkills] = useState([]);
  const [mentorName, setMentorName] = useState(mentorDisplayName);
  const [skillId, setSkillId] = useState(initialSkillId);
  const [topic, setTopic] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      getCategories().catch(() => []),
      getSkills({ limit: 100 }),
      mentorDisplayName ? Promise.resolve(null) : getPublicProfile(mentorId).catch(() => null),
    ])
      .then(([categoriesData, skillsData, mentorProfile]) => {
        if (cancelled) return;
        setCategories(Array.isArray(categoriesData) ? categoriesData : categoriesData?.items || []);
        setSkills(skillsData?.items || []);
        if (mentorProfile?.displayName) {
          setMentorName(mentorProfile.displayName);
        }
      })
      .catch((requestError) => {
        if (!cancelled) setError(requestError.message || "Не удалось загрузить навыки.");
      });
    return () => {
      cancelled = true;
    };
  }, [mentorDisplayName, mentorId]);

  const visibleSkills = categoryId
    ? skills.filter((skill) => String(skill.categoryId) === String(categoryId))
    : skills;

  function handleCategoryChange(nextCategoryId) {
    setCategoryId(nextCategoryId);
    if (nextCategoryId && skillId) {
      const stillMatches = skills.some(
        (skill) =>
          String(skill.id) === String(skillId) &&
          String(skill.categoryId) === String(nextCategoryId),
      );
      if (!stillMatches) {
        setSkillId("");
      }
    }
  }

  async function submit(event) {
    event.preventDefault();
    setIsSaving(true);
    setError("");
    try {
      const created = await createSession({
        mentorId,
        skillId,
        topic: topic.trim(),
        message: message.trim() || undefined,
      });
      onCreated(created);
    } catch (requestError) {
      setError(requestError.message || "Не удалось отправить заявку на занятие.");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="proposal-modal__overlay" onMouseDown={onClose}>
      <form
        className="proposal-modal"
        onMouseDown={(event) => event.stopPropagation()}
        onSubmit={submit}
      >
        <div className="proposal-modal__header">
          <div>
            <h2>Попросить о занятии</h2>
            <p className="proposal-modal__roles">
              Вы — <b>ученик</b>
              {mentorName ? (
                <>
                  {" · "}Ментор — <b>{mentorName}</b>
                </>
              ) : null}
            </p>
          </div>
          <button aria-label="Закрыть" onClick={onClose} type="button">
            ×
          </button>
        </div>

        <div className="proposal-modal__banner">
          <p>
            Оформляйте занятие, когда уже обсудили задачу и удобное время в переписке. После
            завершения урок пойдёт в статистику практики и откроет оценку по навыку.
          </p>
          <ol className="proposal-modal__steps">
            <li>
              <span>1</span> Отправьте тему и навык
            </li>
            <li>
              <span>2</span> Ментор примет заявку
            </li>
            <li>
              <span>3</span> Проведите и оцените урок
            </li>
          </ol>
        </div>

        <label>
          <span>
            Хаб (категория) <small className="proposal-modal__optional">(для фильтрации)</small>
          </span>
          <select
            value={categoryId}
            onChange={(event) => handleCategoryChange(event.target.value)}
          >
            <option value="">Все хабы</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          Навык
          <select required value={skillId} onChange={(event) => setSkillId(event.target.value)}>
            <option value="">Выберите навык</option>
            {visibleSkills.map((skill) => (
              <option key={skill.id} value={skill.id}>
                {skill.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          Тема занятия
          <input
            maxLength={255}
            placeholder="Например, разбор оптимизации JOIN-запросов"
            required
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
          />
        </label>

        <label>
          <span>
            Комментарий к заявке <small className="proposal-modal__optional">(необязательно)</small>
          </span>
          <textarea
            maxLength={10000}
            placeholder="Например, договорились на четверг в 19:00, ссылка на созвон..."
            value={message}
            onChange={(event) => setMessage(event.target.value)}
          />
        </label>

        {error && (
          <p className="proposal-modal__error" role="alert">
            {error}
          </p>
        )}

        <div className="proposal-modal__footer">
          <button className="quiet" onClick={onClose} type="button">
            Отмена
          </button>
          <button disabled={isSaving} type="submit">
            {isSaving ? "Отправляем…" : "Отправить заявку"}
          </button>
        </div>
      </form>
    </div>
  );
}

export default SessionProposalModal;
