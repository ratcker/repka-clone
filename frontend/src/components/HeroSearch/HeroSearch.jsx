import Icon from "../ui/Icon.jsx";

function HeroSearch({ query, onQueryChange }) {
  return (
    <section className="hero-section" aria-labelledby="hero-title">
      <div className="hero-copy">
        <p className="section-kicker">ПЛАТФОРМА, ГДЕ ЗНАНИЯ РАБОТАЮТ</p>
        <h1 id="hero-title">
          Найдите ответ.<br />
          <span>Поделитесь опытом.</span>
        </h1>
        <p className="hero-description">
          Репка объединяет людей, которые готовы учиться друг у друга,
          обсуждать реальные задачи и превращать знания в подтверждённый опыт.
        </p>

        <label className="hero-search">
          <Icon name="search" size={22} />
          <span className="sr-only">Поиск по темам и навыкам</span>
          <input
            type="search"
            value={query}
            onChange={(event) => onQueryChange(event.target.value)}
            placeholder="Например, React, Figma или разговорный английский"
          />
          <kbd>⌘ K</kbd>
        </label>
      </div>

      <div className="hero-visual" aria-hidden="true">
        <div className="orbit orbit-one" />
        <div className="orbit orbit-two" />
        <div className="hero-card card-question">
          <span className="mini-avatar tone-clay">КМ</span>
          <div><b>Есть вопрос?</b><small>Участники рядом</small></div>
        </div>
        <div className="hero-card card-skill">
          <span className="visual-icon"><Icon name="spark" size={21} /></span>
          <div><b>+1 навык</b><small>через практику</small></div>
        </div>
        <div className="hero-core">
          <span>Р</span>
          <small>ЗНАНИЯ<br />В ДВИЖЕНИИ</small>
        </div>
      </div>
    </section>
  );
}

export default HeroSearch;
