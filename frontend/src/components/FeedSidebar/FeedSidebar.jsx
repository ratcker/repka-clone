import { Link } from "react-router-dom";
import Avatar from "../Avatar/Avatar.jsx";
import Icon from "../ui/Icon.jsx";
import "./feed-sidebar.css";

function FeedSidebar({ user, skills, activeSkill, onSkillChange, onReset }) {
  return (
    <aside
      className="feed-sidebar"
      aria-label={user ? "Моё пространство" : "Дополнительная информация"}
    >
      {user ? (
        <section className="feed-sidebar__welcome">
          <Avatar src={user.avatarUrl} name={user.displayName} size={38} />
          <div>
            <p>МОЁ ПРОСТРАНСТВО</p>
            <h2>{user.displayName}</h2>
            <span>Продолжайте учиться через практику</span>
          </div>
        </section>
      ) : (
        <section className="feed-sidebar__welcome feed-sidebar__welcome--guest">
          <span className="feed-sidebar__welcome-mark" aria-hidden="true"><Icon name="spark" size={17} /></span>
          <div>
            <p>СООБЩЕСТВО РЕПКА</p>
            <h2>Нужна помощь?</h2>
            <span>Изучайте вопросы, навыки и находите единомышленников.</span>
            <Link className="feed-sidebar__about-link" to="/about">О проекте Репка →</Link>
          </div>
        </section>
      )}

      <section className="feed-sidebar__card">
        <div className="feed-sidebar__title">
          <div>
            <span className="feed-sidebar__icon"><Icon name="compass" size={17} /></span>
            <h2>Навыки</h2>
          </div>
          <button type="button" onClick={onReset}>Сбросить</button>
        </div>
        <div className="feed-sidebar__skills">
          {skills.map((skill) => (
            <button
              key={skill.id}
              className={activeSkill === skill.id ? "active" : undefined}
              type="button"
              onClick={() => onSkillChange(skill.id)}
            >
              {skill.name}
            </button>
          ))}
        </div>
      </section>

      <section className="feed-sidebar__card feed-sidebar__card--practice">
        <span className="feed-sidebar__practice-icon"><Icon name="spark" size={20} /></span>
        <p>СЛЕДУЮЩИЙ ШАГ</p>
        <h2>Найдите человека для практики</h2>
        <span>Откройте обсуждение, напишите автору в личные сообщения и договоритесь о занятии.</span>
      </section>
    </aside>
  );
}

export default FeedSidebar;
