import { Link } from "react-router-dom";
import Logo from "../../components/Logo/Logo.jsx";
import "./NotFoundPage.css";

function NotFoundPage() {
  return (
    <main className="not-found-page">
      <div className="not-found-page__glow" aria-hidden="true" />
      <Logo className="not-found-page__background-logo" size={620} />

      <section className="not-found-page__content" aria-labelledby="not-found-title">
        <p className="not-found-page__code">ОШИБКА · 404</p>
        <h1 id="not-found-title">Кажется, эта репка ещё не выросла.</h1>
        <span className="not-found-page__description">
          Такой страницы нет или она уже переехала. Вернитесь в сообщество — там точно
          найдётся тема для разговора.
        </span>
        <div className="not-found-page__actions">
          <Link to="/">На главную</Link>
          <Link className="not-found-page__about-link" to="/about">О проекте</Link>
        </div>
      </section>

      <p className="not-found-page__footer">Репка · учимся друг у друга</p>
    </main>
  );
}

export default NotFoundPage;
