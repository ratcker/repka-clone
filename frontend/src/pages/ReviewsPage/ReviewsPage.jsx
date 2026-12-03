import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getAccessToken, getMyProfile, getPublicProfile } from "../../api/client.js";
import { getUserReviews } from "../../api/reviewsApi.js";
import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import WorkspaceSidebar from "../../components/WorkspaceSidebar/WorkspaceSidebar.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import "./ReviewsPage.css";

function ReviewScore({ label, value }) {
  if (value == null) return <span>{label} <b className="review-score">Нет оценки</b></span>;
  const tone = value <= 2 ? "low" : value <= 4 ? "medium" : "high";
  return <span>{label} <b className={`review-score review-score--${tone}`}>{value}/5</b></span>;
}

function ReviewsPage({ isOwnProfile = false }) {
  const { userId } = useParams();
  const navigate = useNavigate();
  const auth = useAuth();

  const [profile, setProfile] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadData() {
      setIsLoading(true);
      setError("");

      try {
        const loadedProfile = isOwnProfile
          ? await getMyProfile()
          : await getPublicProfile(userId);

        if (cancelled) return;
        setProfile(loadedProfile);

        const targetId = loadedProfile?.userId || loadedProfile?.id || userId;
        if (targetId) {
          const items = await getUserReviews(targetId);
          if (!cancelled) {
            setReviews(items);
          }
        }
      } catch (requestError) {
        if (!cancelled) {
          setError(requestError?.message || "Не удалось загрузить отзывы.");
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    loadData();
    return () => {
      cancelled = true;
    };
  }, [isOwnProfile, userId]);

  async function handleLogout() {
    try {
      await auth?.logout?.();
    } finally {
      navigate("/about");
    }
  }

  const hasAuthenticatedViewer = Boolean(auth?.isAuthenticated || getAccessToken());
  const headerUser = auth?.user
    ? { displayName: auth.user.displayName || auth.user.email, avatarUrl: auth.user.avatarUrl }
    : null;
  const backPath = isOwnProfile ? "/profile" : `/users/${userId}`;

  return (
    <div className="reviews-page">
      <SiteHeader user={headerUser} onLogout={headerUser ? handleLogout : undefined} />
      <div className={hasAuthenticatedViewer ? "reviews-page__body" : "reviews-page__body reviews-page__body--guest"}>
        {hasAuthenticatedViewer && <WorkspaceSidebar activeItem="" />}
        <main className="reviews-page__main">
          <div className="reviews-page__breadcrumbs" aria-label="Хлебные крошки">
            <Link to="/hubs">Главная</Link>
            <span aria-hidden="true">/</span>
            <Link to={backPath}>{isOwnProfile ? "Мой профиль" : profile?.displayName || "Профиль"}</Link>
            <span aria-hidden="true">/</span>
            <span>Отзывы</span>
          </div>

          <section className="reviews-page__hero">
            <div>
              <p className="reviews-page__kicker">ОБРАТНАЯ СВЯЗЬ ПОСЛЕ ЗАНЯТИЙ</p>
              <h1>
                {profile?.displayName
                  ? `Отзывы: ${profile.displayName}`
                  : "Отзывы после занятий"}
              </h1>
              <p className="reviews-page__sub">
                Всего отзывов: <b>{reviews.length}</b>
              </p>
            </div>
            <Link className="reviews-page__back" to={backPath}>
              ← Вернуться в профиль
            </Link>
          </section>

          <section className="reviews-page__card">
            {isLoading ? (
              <p role="status">Загрузка отзывов…</p>
            ) : error ? (
              <p role="alert">{error}</p>
            ) : reviews.length > 0 ? (
              <ul className="reviews-page__list">
                {reviews.map((review) => {
                  const authorId = review.learner?.id || review.learnerId || review.author?.id || review.authorId;
                  const authorName = review.learner?.displayName || review.learnerName || review.author?.displayName || "Ученик";
                  const skillName = review.skill?.name || review.skillName || "Навык";

                  return (
                    <li className="reviews-page__item" key={review.id}>
                      <div className="reviews-page__item-top">
                        {authorId ? (
                          <Link to={`/users/${authorId}`}>{authorName}</Link>
                        ) : (
                          <strong>{authorName}</strong>
                        )}
                        <time>
                          {new Intl.DateTimeFormat("ru-RU", { dateStyle: "medium" }).format(
                            new Date(review.sessionEndedAt || review.createdAt),
                          )}
                        </time>
                      </div>
                      <p className="reviews-page__skill">{skillName}</p>
                      <div className="reviews-page__scores">
                        <ReviewScore label="Знания" value={review.scores?.knowledge ?? review.knowledgeScore} />
                        <ReviewScore label="Коммуникация" value={review.scores?.communication ?? review.communicationScore} />
                        <ReviewScore label="Результат" value={review.scores?.effectiveness ?? review.effectivenessScore ?? review.outcomeScore} />
                      </div>
                      {review.comment && <p className="reviews-page__comment">{review.comment}</p>}
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p className="reviews-page__sub">Отзывов после занятий пока нет.</p>
            )}
          </section>
        </main>
      </div>
    </div>
  );
}

export default ReviewsPage;
