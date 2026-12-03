import { Link } from "react-router-dom";
import Avatar from "../Avatar/Avatar.jsx";
import Logo from "../Logo/Logo.jsx";
import "./header.css";

function Header({ user = null, onLogout, isAuthLoading = false }) {
  return (
    <>
      <header className="workspace-header">
        <Link
          className="workspace-header__brand"
          to={user || isAuthLoading ? "/hubs" : "/about"}
          aria-label="Репка — на главную"
        >
          <Logo size={27} />
          <span>Репка</span>
          <span className="workspace-header__beta">бета</span>
        </Link>

        <div className="workspace-header__actions">
          {isAuthLoading ? (
            <span className="workspace-header__loading" role="status">Проверяем вход…</span>
          ) : user ? (
            <>
              <Link className="workspace-header__user" to="/profile">
                <Avatar src={user.avatarUrl} name={user.displayName} size={28} />
                <span>{user.displayName}</span>
              </Link>
              <button className="workspace-header__logout" type="button" onClick={onLogout}>
                Выйти
              </button>
            </>
          ) : (
            <>
              <Link className="workspace-header__login" to="/login">Войти</Link>
              <Link className="workspace-header__register" to="/register">Зарегистрироваться</Link>
            </>
          )}
        </div>
      </header>
      {user && (
        <nav className="workspace-header__mobile-nav" aria-label="Мобильная навигация">
          <Link to="/hubs">Хабы</Link>
          <Link to="/messages">Сообщения</Link>
          <Link to="/sessions">Занятия</Link>
          <Link to="/profile">Профиль</Link>
        </nav>
      )}
    </>
  );
}

export default Header;
