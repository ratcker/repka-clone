import { Link, useNavigate } from "react-router-dom";
import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import "./AboutPage.css";

const principles = [
  {
    number: "01",
    title: "Учиться на реальных задачах",
    text: "Вопросы и обсуждения в тематических хабах помогают получить помощь именно тогда, когда она нужна.",
  },
  {
    number: "02",
    title: "Практиковаться вместе",
    text: "Участники находят партнёров для занятий, договариваются о формате и закрепляют опыт практикой.",
  },
  {
    number: "03",
    title: "Подтверждать опыт делом",
    text: "Репутация строится на завершённых занятиях, отзывах и подтверждённых навыках, а не только на самоописании.",
  },
];

const features = [
  "Тематические хабы и общая лента вопросов",
  "Контролируемый каталог категорий и навыков",
  "Профиль с опытом, целями и показателями",
  "Личные сообщения и договорённости о занятиях",
  "Отзывы после практики и репутация по навыкам",
  "Экспертное подтверждение навыков и модерация",
];

function AboutPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const headerUser = auth?.user
    ? {
        displayName: auth.user.displayName || auth.user.email,
        avatarUrl: auth.user.avatarUrl,
      }
    : null;

  async function handleLogout() {
    try {
      await auth?.logout?.();
    } finally {
      navigate("/about");
    }
  }

  return (
    <div className="about-page">
      <SiteHeader user={headerUser} onLogout={handleLogout} />
      <main className="about-main">
        <section className="about-hero" aria-labelledby="about-title">
          <p>О ПРОЕКТЕ</p>
          <h1 id="about-title">Репка — платформа взаимного обучения и подтверждённого опыта.</h1>
          <span>
            Здесь люди находят партнёров для обучения, обсуждают профессиональные задачи и
            превращают совместную практику в доказуемые навыки.
          </span>
          <div className="about-hero__actions">
            {auth?.isAuthenticated ? (
              <>
                <Link to="/hubs">Перейти в хабы</Link>
                <Link className="about-hero__secondary" to="/profile">Мой профиль</Link>
              </>
            ) : (
              <>
                <Link to="/register">Присоединиться к сообществу</Link>
                <Link className="about-hero__secondary" to="/hubs">Посмотреть ленту</Link>
              </>
            )}
          </div>
        </section>

        <section className="about-principles" aria-labelledby="principles-title">
          <div className="about-section-title">
            <p>КАК ЭТО РАБОТАЕТ</p>
            <h2 id="principles-title">Знания ценнее, когда ими делятся</h2>
          </div>
          <ol>
            {principles.map((principle) => (
              <li key={principle.number}>
                <span>{principle.number}</span>
                <h3>{principle.title}</h3>
                <p>{principle.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="about-proof" aria-labelledby="proof-title">
          <div>
            <p>ПРИНЦИП PROOF-OF-SKILL</p>
            <h2 id="proof-title">Репутация — это не только слова о себе.</h2>
          </div>
          <p>
            Мы хотим, чтобы профессиональная репутация опиралась на историю практики,
            обратную связь после занятий и, в дальнейшем, независимую экспертную верификацию.
            Роли ученика и ментора не закрепляются за человеком: в разных занятиях ими могут
            быть разные участники.
          </p>
        </section>

        <section className="about-features" aria-labelledby="features-title">
          <div className="about-section-title">
            <p>ВОЗМОЖНОСТИ ПЛАТФОРМЫ</p>
            <h2 id="features-title">Что объединяет Репка</h2>
          </div>
          <ul>
            {features.map((feature) => <li key={feature}>{feature}</li>)}
          </ul>
        </section>

        <section className="about-status" aria-labelledby="status-title">
          <div>
            <p>ТЕКУЩИЙ ЭТАП</p>
            <h2 id="status-title">Мы развиваем MVP открыто и поэтапно</h2>
          </div>
          <p>
            Уже работают тематические хабы с вопросами и комментариями, личная переписка,
            проведение занятий, отзывы и три независимые шкалы репутации: Hard Skills, Soft Skills и глобальная карма.
          </p>
        </section>
      </main>
    </div>
  );
}

export default AboutPage;
