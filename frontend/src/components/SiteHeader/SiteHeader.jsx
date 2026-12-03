import Avatar from "../Avatar/Avatar.jsx";
import Logo from "../Logo/Logo.jsx";
import "./site-header.css";

function UserActions({ user, onLogout }) {
  const displayName = user.displayName ?? user.name ?? "";

  return (
    <>
      <a
        className="site-header__user"
        href="/profile"
        aria-label={`Профиль: ${displayName}`}
        title={displayName}
      >
        <Avatar src={user.avatarUrl} name={displayName} size={38} />
        <span className="site-header__user-name">{displayName}</span>
      </a>
      {onLogout && (
        <button className="site-header__logout" type="button" onClick={onLogout}>
          Выйти
        </button>
      )}
    </>
  );
}

export default function SiteHeader({ user = null, beta = true, children, onLogout }) {
  const brandHref = user ? "/hubs" : "/about";

  return (
    <>
      <header className="site-header">
        <a className="site-header__brand" href={brandHref} aria-label="Репка — на главную">
          <Logo size={32} />
          <span className="site-header__name">Репка</span>
          {beta && <span className="site-header__beta">бета</span>}
        </a>

        <div className="site-header__actions">
          {children ??
            (user ? (
              <UserActions user={user} onLogout={onLogout} />
            ) : (
              <>
                <a className="site-header__login" href="/login">
                  Войти
                </a>
                <a className="site-header__register" href="/register">
                  Зарегистрироваться
                </a>
              </>
            ))}
        </div>
      </header>
      {user && (
        <nav className="site-header__mobile-nav" aria-label="Мобильная навигация">
          <a href="/hubs">Хабы</a>
          <a href="/messages">Сообщения</a>
          <a href="/sessions">Занятия</a>
          <a href="/profile">Профиль</a>
        </nav>
      )}
    </>
  );
}
