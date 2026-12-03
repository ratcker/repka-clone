import { useEffect, useState } from "react";
import {
  getAccessToken,
  getCurrentUser,
  getMyProfile,
  getPublicProfile,
  logoutUser,
  updateMyProfile,
} from "../../api/client.js";
import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import SkillMetricCard from "../../components/SkillMetricCard/SkillMetricCard.jsx";
import WorkspaceSidebar from "../../components/WorkspaceSidebar/WorkspaceSidebar.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { getUserMetrics } from "../../api/metricsApi.js";
import "./ProfilePage.css";

function pluralizeRu(count, one, few, many) {
  const n = Math.abs(Number(count) || 0);
  const mod100 = n % 100;
  if (mod100 >= 11 && mod100 <= 14) return many;
  const mod10 = n % 10;
  if (mod10 === 1) return one;
  if (mod10 >= 2 && mod10 <= 4) return few;
  return many;
}

const EMPTY_PROFILE = {
  id: "",
  displayName: "",
  initials: "",
  location: "",
  avatarUrl: "",
  bio: "",
  skills: [],
  softSkills: { averageScore: null, reviewsCount: 0 },
  karma: 0,
  stats: {
    completedSessionsCount: 0,
    reviewsCount: 0,
    uniqueLearnersCount: 0,
  },
  resumeUrl: "",
};

function getInitials(displayName = "") {
  return displayName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

function getPublicUserIdFromPath() {
  const match = window.location.pathname.match(/^\/users\/([^/]+)/);
  return match ? match[1] : null;
}

function mergeProfileData(base, apiData) {
  const baseObj = base || EMPTY_PROFILE;
  const displayName = apiData.displayName ?? baseObj.displayName ?? "";
  const hardSkills = apiData.hardSkills ?? apiData.skills;
  const softSkills = apiData.softSkills
    ? {
        averageScore: apiData.softSkills.value ?? apiData.softSkills.averageScore ?? null,
        reviewsCount: apiData.reviewsCount ?? apiData.softSkills.reviewsCount ?? 0,
      }
    : baseObj.softSkills;
  const stats = apiData.stats
    ? apiData.stats
    : {
        ...baseObj.stats,
        completedSessionsCount: apiData.completedSessionsCount
          ?? baseObj.stats.completedSessionsCount,
        reviewsCount: apiData.reviewsCount ?? baseObj.stats.reviewsCount,
        uniqueLearnersCount: apiData.uniqueLearnersCount
          ?? baseObj.stats.uniqueLearnersCount,
      };
  return {
    ...baseObj,
    id: apiData.userId || baseObj.id,
    displayName,
    initials: getInitials(displayName),
    avatarUrl: apiData.avatarUrl ?? baseObj.avatarUrl,
    bio: apiData.bio ?? baseObj.bio,
    location: apiData.location ?? baseObj.location,
    skills: Array.isArray(hardSkills)
      ? hardSkills.map((skill) => ({ ...skill, name: skill.name ?? skill.skillName }))
      : baseObj.skills,
    softSkills,
    karma: apiData.karma ?? baseObj.karma,
    stats,
    resumeUrl: apiData.resumeUrl ?? baseObj.resumeUrl,
  };
}

function Rating({ value }) {
  if (value === null) return <span className="no-rating">Пока нет оценок</span>;
  return <span className="rating-value"><b>{value.toFixed(1)}</b> / 5</span>;
}

function navigateTo(path) {
  window.location.assign(path);
}

function ProfilePage({ isOwnProfile = true, userId = null, navigate = navigateTo }) {
  const auth = useAuth();
  const [profile, setProfile] = useState(null);
  const [viewer, setViewer] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [isNotFound, setIsNotFound] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [metricsUnavailable, setMetricsUnavailable] = useState(false);
  const [formValues, setFormValues] = useState({
    displayName: "",
    avatarUrl: "",
    bio: "",
    location: "",
  });

  useEffect(() => {
    let isCancelled = false;
    const targetUserId = userId || (!isOwnProfile ? getPublicUserIdFromPath() : null);

    async function loadProfile() {
      const hasToken = Boolean(getAccessToken());
      if (isOwnProfile && !hasToken) {
        setIsLoading(false);
        navigate("/login");
        return;
      }
      if (!isOwnProfile && !targetUserId) {
        setIsNotFound(true);
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      setLoadError(null);
      setIsNotFound(false);

      try {
        if (isOwnProfile) {
          const data = await getMyProfile();

          if (isCancelled || !data) {
            return;
          }

          const merged = mergeProfileData(EMPTY_PROFILE, data);
          setProfile(merged);
          setViewer({
            id: merged.id,
            displayName: merged.displayName,
            initials: merged.initials,
          });
          setFormValues({
            displayName: data.displayName ?? "",
            avatarUrl: data.avatarUrl ?? "",
            bio: data.bio ?? "",
            location: data.location ?? "",
          });
        } else {
          const [data, meData] = await Promise.all([
            getPublicProfile(targetUserId),
            hasToken ? getCurrentUser().catch(() => null) : Promise.resolve(null),
          ]);

          if (isCancelled || !data) {
            return;
          }

          setProfile(mergeProfileData(EMPTY_PROFILE, data));
          if (meData?.displayName) {
            setViewer({
              id: meData.id,
              displayName: meData.displayName,
              initials: getInitials(meData.displayName),
            });
          } else {
            setViewer(null);
          }
        }
      } catch (error) {
        if (!isCancelled) {
          if (error?.status === 404 || error?.code === "USER_NOT_FOUND") {
            setIsNotFound(true);
          } else {
            setLoadError(error?.message || "Не удалось загрузить данные профиля.");
          }
        }
      } finally {
        if (!isCancelled) {
          setIsLoading(false);
        }
      }
    }

    loadProfile();
    return () => {
      isCancelled = true;
    };
  }, [isOwnProfile, navigate, userId]);

  useEffect(() => {
    if (!profile?.id) return undefined;
    let isCancelled = false;

    getUserMetrics(profile.id)
      .then((metrics) => {
        if (!isCancelled) {
          setMetricsUnavailable(false);
          setProfile((current) => mergeProfileData(current, metrics));
        }
      })
      .catch((error) => {
        if (!isCancelled) setMetricsUnavailable(error?.status === 404);
      });

    return () => { isCancelled = true; };
  }, [profile?.id]);

  function updateForm(event) {
    const { name, value } = event.target;
    setFormValues((current) => ({ ...current, [name]: value }));
  }

  async function saveProfile(event) {
    event.preventDefault();
    const displayName = formValues.displayName.trim();
    const bio = formValues.bio.trim();
    if (!displayName) {
      setNotice("Имя профиля не может быть пустым.");
      return;
    }

    const payload = {
      displayName,
      avatarUrl: formValues.avatarUrl?.trim() || null,
      bio: bio || null,
      location: formValues.location?.trim() || null,
    };

    setIsSaving(true);
    try {
      const updated = await updateMyProfile(payload);
      setProfile((current) => mergeProfileData(current, updated));
      setViewer({
        displayName: updated.displayName || displayName,
        initials: getInitials(updated.displayName || displayName),
      });
      setIsEditing(false);
      setNotice("Изменения профиля сохранены.");
    } catch (error) {
      setNotice(error?.message || "Не удалось сохранить изменения профиля.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleLogout() {
    try {
      if (auth?.logout) {
        await auth.logout();
      } else {
        await logoutUser();
      }
    } catch {
      // Локальные токены очищаются в logoutUser независимо от ответа backend.
    } finally {
      navigate("/");
    }
  }

  if (isOwnProfile && !getAccessToken()) {
    return (
      <main className="profile-main" aria-live="polite">
        <p>Для просмотра профиля необходимо войти. Переходим на страницу входа…</p>
      </main>
    );
  }

  const headerUser = isOwnProfile && profile ? profile : viewer;
  const isViewingOwnProfile = isOwnProfile || Boolean(profile?.id && viewer?.id === profile.id);
  const hasAuthenticatedViewer = Boolean(getAccessToken());
  const practicedSkills = profile
    ? profile.skills.filter((skill) => skill.completedSessionsCount !== 0)
    : [];

  return (
    <div className="profile-page">
      <div className="profile-app-shell">
        <SiteHeader
          user={
            headerUser
              ? { displayName: headerUser.displayName, avatarUrl: headerUser.avatarUrl }
              : null
          }
          onLogout={headerUser ? handleLogout : undefined}
        />

        <div
          className={
            hasAuthenticatedViewer
              ? "profile-app-body"
              : "profile-app-body profile-app-body--guest"
          }
        >
          {hasAuthenticatedViewer && <WorkspaceSidebar activeItem="" />}
          <div className="profile-app-content">
            <main className="profile-main">
        <div className="profile-breadcrumbs" aria-label="Хлебные крошки">
          <a href="/hubs">Главная</a>
          <span aria-hidden="true">/</span>
          <span>{isOwnProfile ? "Мой профиль" : "Профиль участника"}</span>
        </div>

        {isLoading && (
          <section className="profile-card" role="status" aria-live="polite">
            <p>Загрузка профиля…</p>
          </section>
        )}

        {!isLoading && isNotFound && (
          <section className="profile-card" role="alert">
            <h1>Пользователь не найден</h1>
            <p className="profile-bio">
              Профиль с указанным идентификатором не существует или был удалён.
            </p>
          </section>
        )}

        {!isLoading && loadError && (
          <section className="profile-card" role="alert">
            <h1>Ошибка загрузки профиля</h1>
            <p className="profile-bio">{loadError}</p>
          </section>
        )}

        {!isLoading && !isNotFound && !loadError && profile && (
          <>
            <section className="profile-hero" aria-labelledby="profile-name">
              <div className="profile-avatar" aria-hidden="true">
                {profile.avatarUrl ? <img src={profile.avatarUrl} alt="" /> : profile.initials}
              </div>
              <div className="profile-identity">
                <p>{isOwnProfile ? "ЛИЧНЫЙ ПРОФИЛЬ" : "УЧАСТНИК ПЛАТФОРМЫ"}</p>
                <h1 id="profile-name">{profile.displayName}</h1>
                <div className="profile-meta">
                  <span>{profile.location || "Город не указан"}</span>
                </div>
              </div>
              {isViewingOwnProfile ? (
                isOwnProfile ? (
                  <div className="public-profile-actions">
                    <button
                      className="edit-profile-button"
                      type="button"
                      onClick={() => setIsEditing(true)}
                    >
                      <span aria-hidden="true">✎</span> Редактировать профиль
                    </button>
                  </div>
                ) : (
                  <a className="edit-profile-button" href="/profile">Перейти в мой профиль</a>
                )
              ) : (
                <div className="public-profile-actions">
                  <button
                    type="button"
                    onClick={() =>
                      navigate(`/messages?userId=${encodeURIComponent(profile.id)}`)
                    }
                  >
                    Написать
                  </button>
                </div>
              )}
            </section>

            {notice && (
              <div className="profile-notice" role="status">
                {notice}
                <button type="button" onClick={() => setNotice("")} aria-label="Закрыть уведомление">
                  ×
                </button>
              </div>
            )}

            {isOwnProfile && isEditing && (
              <form className="profile-card edit-profile-form" onSubmit={saveProfile}>
                <div className="card-heading">
                  <p>РЕДАКТИРОВАНИЕ</p>
                  <h2>Личные данные</h2>
                </div>
                <div className="edit-fields">
                  <label>
                    Имя
                    <input
                      name="displayName"
                      value={formValues.displayName}
                      onChange={updateForm}
                      maxLength={50}
                    />
                  </label>
                  <label>
                    Город
                    <input
                      name="location"
                      value={formValues.location}
                      onChange={updateForm}
                      maxLength={100}
                    />
                  </label>
                  <label className="wide-field">
                    Ссылка на аватар
                    <input
                      name="avatarUrl"
                      type="text"
                      value={formValues.avatarUrl}
                      onChange={updateForm}
                      placeholder="https://example.com/avatar.jpg"
                    />
                  </label>
                  <label className="wide-field">
                    О себе
                    <textarea
                      name="bio"
                      value={formValues.bio}
                      onChange={updateForm}
                      maxLength={500}
                      rows={4}
                    />
                  </label>
                </div>
                <div className="edit-form-actions">
                  <button type="button" onClick={() => setIsEditing(false)}>
                    Отмена
                  </button>
                  <button type="submit" disabled={isSaving}>
                    Сохранить
                  </button>
                </div>
              </form>
            )}

            <div className="profile-grid">
              <div className="profile-content">
                <section className="profile-card about-card" aria-labelledby="about-title">
                  <div className="card-heading">
                    <p>О ПОЛЬЗОВАТЕЛЕ</p>
                    <h2 id="about-title">О себе</h2>
                  </div>
                  <p className="profile-bio">
                    {profile.bio || "Пользователь пока ничего не рассказал о себе."}
                  </p>
                </section>

                <section className="profile-card skills-card" aria-labelledby="skills-title">
                  <div className="card-heading">
                    <p>HARD SKILLS</p>
                    <h2 id="skills-title">Навыки и оценки</h2>
                  </div>
                  {metricsUnavailable && <p className="reviews-demo-note">Показатели пока недоступны: сервис метрик ещё не подключён.</p>}
                  {practicedSkills.length > 0 ? (
                    <div className="skill-list">
                      {practicedSkills.map((skill) => (
                        <SkillMetricCard key={skill.name} skill={skill} />
                      ))}
                    </div>
                  ) : (
                    <p className="profile-bio">Навыки пока не добавлены.</p>
                  )}
                </section>

                <button
                  className="profile-reviews-link"
                  type="button"
                  onClick={() =>
                    navigate(
                      isOwnProfile
                        ? "/profile/reviews"
                        : `/users/${encodeURIComponent(profile.id)}/reviews`,
                    )
                  }
                >
                  <span>Отзывы после занятий ({profile.stats.reviewsCount})</span>
                  <span aria-hidden="true">→</span>
                </button>
              </div>

              <aside className="profile-sidebar" aria-label="Репутация профиля">
                <section className="profile-card reputation-card">
                  <p className="sidebar-label">SOFT SKILLS</p>
                  <Rating value={profile.softSkills.averageScore} />
                  <small>
                    На основе {profile.softSkills.reviewsCount}{" "}
                    {pluralizeRu(profile.softSkills.reviewsCount, "отзыва", "отзывов", "отзывов")} после занятий
                  </small>
                </section>
                <section className="profile-card reputation-card karma-card">
                  <p className="sidebar-label">ГЛОБАЛЬНАЯ КАРМА</p>
                  <strong className="karma-value">
                    {profile.karma > 0 ? `+${profile.karma}` : profile.karma}
                  </strong>
                  <small>Баллы за активность в хабах, публикации, комментарии и реакции</small>
                </section>
                <section className="profile-card reputation-card">
                  <p className="sidebar-label">ПРАКТИКА</p>
                  <strong>Общая статистика</strong>
                  <div className="practice-metrics">
                    <span>
                      <b>{profile.stats.completedSessionsCount}</b>{" "}
                      {pluralizeRu(
                        profile.stats.completedSessionsCount,
                        "завершённое занятие",
                        "завершённых занятия",
                        "завершённых занятий",
                      )}
                    </span>
                    <span>
                      <b>{profile.stats.reviewsCount}</b>{" "}
                      {pluralizeRu(profile.stats.reviewsCount, "отзыв", "отзыва", "отзывов")}
                    </span>
                    <span>
                      <b>{profile.stats.uniqueLearnersCount}</b>{" "}
                      {pluralizeRu(
                        profile.stats.uniqueLearnersCount,
                        "уникальный ученик",
                        "уникальных ученика",
                        "уникальных учеников",
                      )}
                    </span>
                  </div>
                </section>
                {!isOwnProfile && profile.resumeUrl && (
                  <a className="resume-link" href={profile.resumeUrl}>
                    Посмотреть резюме кандидата →
                  </a>
                )}
              </aside>
            </div>
          </>
        )}
      </main>

            <footer className="profile-footer">
              <span>© 2026 Репка</span>
              <span>Знания становятся ценнее, когда ими делятся.</span>
            </footer>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ProfilePage;
