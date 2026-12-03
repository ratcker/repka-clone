import { useEffect, useId, useState } from "react";
import { loginUser, registerUser } from "../../api/client.js";
import authCommunityImage from "../../assets/auth-community.jpg";
import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import Icon from "../../components/ui/Icon.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import "./AuthPage.css";

const initialValues = {
  displayName: "",
  email: "",
  password: "",
  confirmPassword: "",
  acceptedTerms: false,
};

function validateAuthForm(values, isRegister) {
  const errors = {};
  const displayName = values.displayName.trim();
  const email = values.email.trim();

  if (isRegister && (displayName.length < 1 || displayName.length > 50)) {
    errors.displayName = "Введите имя длиной от 1 до 50 символов";
  }

  if (!email) {
    errors.email = "Введите email";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errors.email = "Введите корректный email";
  }

  if (values.password.length < 8 || values.password.length > 128) {
    errors.password = "Пароль должен содержать от 8 до 128 символов";
  }

  if (isRegister && values.confirmPassword !== values.password) {
    errors.confirmPassword = "Пароли не совпадают";
  }

  if (isRegister && !values.acceptedTerms) {
    errors.acceptedTerms = "Необходимо принять условия использования";
  }

  return errors;
}

function navigateTo(path) {
  window.location.assign(path);
}

function AuthPage({ initialMode = "login", navigate = null }) {
  const auth = useAuth();
  const [isRegister, setIsRegister] = useState(initialMode === "register");
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const formTitleId = useId();

  useEffect(() => {
    setIsRegister(initialMode === "register");
  }, [initialMode]);

  const updateValue = (event) => {
    const { name, type, checked, value } = event.target;
    setValues((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
    setErrors((current) => ({ ...current, [name]: undefined }));
    setMessage("");
  };

  const switchMode = () => {
    const nextIsRegister = !isRegister;
    const nextPath = nextIsRegister ? "/register" : "/login";
    setIsRegister(nextIsRegister);
    setValues(initialValues);
    setErrors({});
    setMessage("");
    setShowPassword(false);

    if (navigate) {
      navigate(nextPath);
    } else if (typeof window !== "undefined" && window.history?.pushState) {
      window.history.pushState({}, "", nextPath);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const nextErrors = validateAuthForm(values, isRegister);
    setErrors(nextErrors);
    setMessage("");

    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    try {
      const email = values.email.trim();
      const password = values.password;

      if (isRegister) {
        if (auth?.register) {
          await auth.register({
            email,
            password,
            displayName: values.displayName.trim(),
            acceptedTerms: values.acceptedTerms,
          });
        } else {
          await registerUser({
            email,
            password,
            displayName: values.displayName.trim(),
            acceptedTerms: values.acceptedTerms,
          });
          await loginUser({ email, password });
        }
      } else if (auth?.login) {
        await auth.login({ email, password });
      } else {
        await loginUser({ email, password });
      }

      setMessage(
        isRegister ? "Аккаунт создан. Переходим в профиль..." : "Вход выполнен. Переходим в профиль...",
      );
      (navigate ?? navigateTo)("/profile");
    } catch (error) {
      if (error?.code === "EMAIL_ALREADY_EXISTS") {
        setErrors((current) => ({ ...current, email: error.message }));
      } else {
        setMessage(error?.message || "Не удалось выполнить запрос. Попробуйте позже.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <SiteHeader>
        <p className="mode-hint">
          {isRegister ? "Уже есть аккаунт?" : "Ещё нет аккаунта?"}{" "}
          <button type="button" className="text-button" onClick={switchMode}>
            {isRegister ? "Войти" : "Создать аккаунт"}
          </button>
        </p>
      </SiteHeader>

      <main className="auth-main">
        <section className="auth-shell" aria-label="Авторизация Репка">
          <aside className="auth-intro">
            <p className="intro-tag">Сообщество взаимного обучения</p>
            <div className="intro-copy">
              <h1>
                {isRegister
                  ? "Не знать — нормально. Разбираться вместе — лучше."
                  : "Учиться — вместе. Расти — на практике."}
              </h1>
              <p>
                {isRegister
                  ? "Реальные вопросы, личные занятия и навыки, за которыми стоит практика."
                  : "Находите людей с нужными навыками, проводите занятия и подтверждайте опыт реальными результатами."}
              </p>
            </div>

            <div className="intro-photo">
              <img
                src={authCommunityImage}
                alt="Участники сообщества Репка обсуждают задачи за общим столом"
              />
            </div>

            <ul className="intro-benefits">
              <li>
                <Icon name="chat" size={16} />
                <span>
                  Спросить
                  <br />
                  без неловкости
                </span>
              </li>
              <li>
                <Icon name="book" size={16} />
                <span>
                  Найти партнёра
                  <br />
                  для практики
                </span>
              </li>
              <li>
                <Icon name="spark" size={16} />
                <span>
                  Подтвердить
                  <br />
                  конкретный навык
                </span>
              </li>
            </ul>
          </aside>

          <section className="auth-panel" aria-labelledby={formTitleId}>
            <div className="form-heading">
              <p className="eyebrow">{isRegister ? "ПЕРВЫЙ ШАГ / АККАУНТ" : "ЛИЧНЫЙ КАБИНЕТ"}</p>
              <h2 id={formTitleId}>{isRegister ? "Начнём с знакомства" : "С возвращением"}</h2>
              <p>
                {isRegister
                  ? "Создайте аккаунт, чтобы задавать вопросы, общаться и договариваться о занятиях."
                  : "Введите данные, указанные при регистрации."}
              </p>
            </div>

            <form className="auth-form" onSubmit={handleSubmit} noValidate>
              {isRegister && (
                <div className="field">
                  <label htmlFor="displayName">Имя или псевдоним</label>
                  <input
                    id="displayName"
                    name="displayName"
                    type="text"
                    autoComplete="name"
                    maxLength={50}
                    placeholder="Как к вам обращаться?"
                    value={values.displayName}
                    onChange={updateValue}
                    aria-invalid={Boolean(errors.displayName)}
                    aria-describedby={errors.displayName ? "displayName-error" : undefined}
                  />
                  {errors.displayName && (
                    <p className="field-error" id="displayName-error" role="alert">
                      {errors.displayName}
                    </p>
                  )}
                </div>
              )}

              <div className="field">
                <label htmlFor="email">Email</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="name@example.com"
                  value={values.email}
                  onChange={updateValue}
                  aria-invalid={Boolean(errors.email)}
                  aria-describedby={errors.email ? "email-error" : undefined}
                />
                {errors.email && (
                  <p className="field-error" id="email-error" role="alert">
                    {errors.email}
                  </p>
                )}
              </div>

              <div className="field">
                <label htmlFor="password">Пароль</label>
                <div className="password-field">
                  <input
                    id="password"
                    name="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete={isRegister ? "new-password" : "current-password"}
                    minLength={8}
                    maxLength={128}
                    placeholder="От 8 символов"
                    value={values.password}
                    onChange={updateValue}
                    aria-invalid={Boolean(errors.password)}
                    aria-describedby={errors.password ? "password-error" : "password-hint"}
                  />
                  <button
                    className="password-toggle"
                    type="button"
                    onClick={() => setShowPassword((current) => !current)}
                    aria-label={showPassword ? "Скрыть пароль" : "Показать пароль"}
                  >
                    {showPassword ? "Скрыть" : "Показать"}
                  </button>
                </div>
                {!errors.password && isRegister && (
                  <p className="field-hint" id="password-hint">
                    От 8 до 128 символов
                  </p>
                )}
                {errors.password && (
                  <p className="field-error" id="password-error" role="alert">
                    {errors.password}
                  </p>
                )}
              </div>

              {isRegister && (
                <div className="field">
                  <label htmlFor="confirmPassword">Подтверждение пароля</label>
                  <input
                    id="confirmPassword"
                    name="confirmPassword"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    placeholder="Повторите пароль"
                    value={values.confirmPassword}
                    onChange={updateValue}
                    aria-invalid={Boolean(errors.confirmPassword)}
                    aria-describedby={errors.confirmPassword ? "confirmPassword-error" : undefined}
                  />
                  {errors.confirmPassword && (
                    <p className="field-error" id="confirmPassword-error" role="alert">
                      {errors.confirmPassword}
                    </p>
                  )}
                </div>
              )}

              {isRegister && (
                <div className="terms-block">
                  <label className="checkbox-label">
                    <input
                      name="acceptedTerms"
                      type="checkbox"
                      checked={values.acceptedTerms}
                      onChange={updateValue}
                      aria-invalid={Boolean(errors.acceptedTerms)}
                      aria-describedby={errors.acceptedTerms ? "terms-error" : undefined}
                    />
                    <span>
                      Я принимаю условия Пользовательского соглашения и подтверждаю ознакомление с
                      Политикой конфиденциальности.
                    </span>
                  </label>
                  {errors.acceptedTerms && (
                    <p className="field-error" id="terms-error" role="alert">
                      {errors.acceptedTerms}
                    </p>
                  )}
                </div>
              )}

              <button className="primary-button" type="submit" disabled={isSubmitting}>
                {isRegister ? "Зарегистрироваться" : "Войти"}
                {isRegister && <span aria-hidden="true">→</span>}
              </button>
              {isRegister && (
                <aside className="email-confirmation">
                  <strong>✉&nbsp; Аккаунт активируется сразу</strong>
                  <span>
                    После регистрации вы автоматически войдёте в профиль и сможете продолжить
                    работу.
                  </span>
                </aside>
              )}
              {message && (
                <p className="form-message" role="status">
                  {message}
                </p>
              )}
            </form>
          </section>
        </section>
      </main>

      <footer className="auth-footer">
        <span>© Репка, 2026</span>
        <nav aria-label="Служебные ссылки">
          <a href="/about">О проекте</a>
        </nav>
      </footer>
    </div>
  );
}

export default AuthPage;
