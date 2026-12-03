import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { getCategories, getPosts, getSkills } from "../../api/postsApi.js";
import CategoryTabs from "../../components/CategoryTabs/CategoryTabs.jsx";
import CreatePostModal from "../../components/CreatePostModal.jsx";
import FeedSidebar from "../../components/FeedSidebar/FeedSidebar.jsx";
import Header from "../../components/layout/Header.jsx";
import PostCard from "../../components/PostCard/PostCard.jsx";
import Icon from "../../components/ui/Icon.jsx";
import WorkspaceSidebar from "../../components/WorkspaceSidebar/WorkspaceSidebar.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import useDebouncedValue from "../../hooks/useDebouncedValue.js";
import "./MainPage.css";

const PAGE_SIZE = 6;
const TONES = ["clay", "blue", "gold", "mint", "violet"];
const ALL_CATEGORY = { id: "all", name: "Все хабы" };
const ALL_SKILL = { id: "all", name: "Все навыки" };

function getInitials(displayName = "") {
  return displayName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

function formatPostDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Дата не указана";
  return new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "short",
    year: date.getFullYear() === new Date().getFullYear() ? undefined : "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function pluralizeRu(count, one, few, many) {
  const mod100 = count % 100;
  if (mod100 >= 11 && mod100 <= 14) return many;
  const mod10 = count % 10;
  if (mod10 === 1) return one;
  if (mod10 >= 2 && mod10 <= 4) return few;
  return many;
}

function toPostCard(post, categoryNames, skillNames, index) {
  const authorName = post.author?.displayName || "Неизвестный пользователь";
  return {
    id: post.id,
    authorId: post.author?.id,
    avatarUrl: post.author?.avatarUrl || "",
    categoryId: post.categoryId,
    category: categoryNames.get(post.categoryId) || "Хаб",
    skillId: post.skillId,
    skill: post.skillId ? skillNames.get(post.skillId) || "Навык" : "Без навыка",
    author: authorName,
    initials: getInitials(authorName) || "?",
    time: formatPostDate(post.createdAt),
    title: post.title,
    excerpt: post.content,
    comments: post.commentsCount ?? 0,
    tone: TONES[index % TONES.length],
  };
}

function MainPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const auth = useAuth();
  const isAuthLoading = Boolean(auth?.isLoading);
  const [query, setQuery] = useState("");
  const [activeCategory, setActiveCategory] = useState(
    () => searchParams.get("categoryId") || "all",
  );
  const [activeSkill, setActiveSkill] = useState("all");
  const [categories, setCategories] = useState([ALL_CATEGORY]);
  const [skills, setSkills] = useState([ALL_SKILL]);
  const [rawPosts, setRawPosts] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [catalogReady, setCatalogReady] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [feedError, setFeedError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [notice, setNotice] = useState("");
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const requestId = useRef(0);
  const currentUser = auth?.user
    ? {
        displayName: auth.user.displayName || auth.user.email,
        avatarUrl: auth.user.avatarUrl,
      }
    : null;
  const debouncedQuery = useDebouncedValue(query);

  const categoryNames = useMemo(
    () => new Map(categories.map((category) => [category.id, category.name])),
    [categories],
  );
  const skillNames = useMemo(
    () => new Map(skills.map((skill) => [skill.id, skill.name])),
    [skills],
  );
  const posts = useMemo(
    () => rawPosts.map((post, index) => toPostCard(post, categoryNames, skillNames, index)),
    [rawPosts, categoryNames, skillNames],
  );

  useEffect(() => {
    let cancelled = false;

    Promise.all([getCategories(), getSkills({ limit: 100 })])
      .then(([categoryItems, skillPage]) => {
        if (cancelled) return;
        setCategories([ALL_CATEGORY, ...(Array.isArray(categoryItems) ? categoryItems : [])]);
        setSkills([ALL_SKILL, ...(skillPage?.items || [])]);
        setCatalogReady(true);
      })
      .catch((error) => {
        if (!cancelled) {
          setFeedError(error?.message || "Не удалось загрузить каталог хабов и навыков.");
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!catalogReady) return undefined;
    const currentRequest = ++requestId.current;

    getPosts({
      categoryId: activeCategory === "all" ? "" : activeCategory,
      skillId: activeSkill === "all" ? "" : activeSkill,
      search: debouncedQuery,
      limit: PAGE_SIZE,
    })
      .then((data) => {
        if (requestId.current !== currentRequest) return;
        setRawPosts(data?.items || []);
        setNextCursor(data?.page?.nextCursor || null);
      })
      .catch((error) => {
        if (requestId.current !== currentRequest) return;
        setRawPosts([]);
        setNextCursor(null);
        setFeedError(error?.message || "Не удалось загрузить публикации.");
      })
      .finally(() => {
        if (requestId.current === currentRequest) setIsLoading(false);
      });

    return undefined;
  }, [activeCategory, activeSkill, catalogReady, debouncedQuery, reloadKey]);

  useEffect(() => {
    function focusSearch(event) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        document.querySelector(".dashboard-search input")?.focus();
      }
    }

    window.addEventListener("keydown", focusSearch);
    return () => window.removeEventListener("keydown", focusSearch);
  }, []);

  useEffect(() => {
    if (!notice) return undefined;
    const timer = window.setTimeout(() => setNotice(""), 3200);
    return () => window.clearTimeout(timer);
  }, [notice]);

  function selectCategory(categoryId) {
    setIsLoading(true);
    setFeedError("");
    setActiveCategory(categoryId);
    setActiveSkill("all");
    setSearchParams(categoryId && categoryId !== "all" ? { categoryId } : {}, { replace: true });
  }

  function resetFilters() {
    setIsLoading(true);
    setFeedError("");
    setQuery("");
    setActiveCategory("all");
    setActiveSkill("all");
    setSearchParams({}, { replace: true });
  }

  function selectSkill(skillId) {
    setIsLoading(true);
    setFeedError("");
    setActiveSkill(skillId);
  }

  function changeQuery(value) {
    setIsLoading(true);
    setFeedError("");
    setQuery(value);
  }

  function retryFeed() {
    setIsLoading(true);
    setFeedError("");
    setReloadKey((value) => value + 1);
  }

  async function loadMore() {
    if (!nextCursor || isLoadingMore) return;
    setIsLoadingMore(true);
    try {
      const data = await getPosts({
        categoryId: activeCategory === "all" ? "" : activeCategory,
        skillId: activeSkill === "all" ? "" : activeSkill,
        search: debouncedQuery,
        cursor: nextCursor,
        limit: PAGE_SIZE,
      });
      setRawPosts((items) => [...items, ...(data?.items || [])]);
      setNextCursor(data?.page?.nextCursor || null);
    } catch (error) {
      setFeedError(error?.message || "Не удалось загрузить следующую страницу.");
    } finally {
      setIsLoadingMore(false);
    }
  }

  function showIntegrationNotice(message) {
    setNotice(message);
  }

  async function handleLogout() {
    await auth?.logout?.();
    showIntegrationNotice("Вы вышли из аккаунта.");
  }

  return (
    <div className="main-page">
      <Header user={currentUser} onLogout={handleLogout} isAuthLoading={isAuthLoading} />

      <div className={currentUser ? "main-workspace" : "main-workspace main-workspace--guest"}>
        {currentUser && <WorkspaceSidebar activeItem="Хабы" />}

        <main className={`main-content${currentUser ? " main-content--authenticated" : " main-content--guest"}`}>
          <div className="dashboard-container">
            <section className="dashboard-intro" aria-labelledby="feed-title">
              <div>
                <p className="section-kicker">ОБЩАЯ ЛЕНТА</p>
                <h1 id="feed-title">Здесь знания становятся практикой</h1>
                <p>
                  Задавайте вопросы, находите единомышленников и превращайте опыт в
                  подтверждённые навыки.
                </p>
              </div>
              <button
                className="create-post-button"
                type="button"
                disabled={isAuthLoading}
                onClick={() => (currentUser ? setIsCreateOpen(true) : navigate("/login"))}
              >
                <span aria-hidden="true">+</span>{" "}
                {isAuthLoading
                  ? "Проверяем вход…"
                  : currentUser
                    ? "Задать вопрос"
                    : "Войти, чтобы задать вопрос"}
              </button>
            </section>

            <section className="feed-controls" aria-label="Поиск и фильтры ленты">
              <label className="dashboard-search">
                <Icon name="search" size={18} />
                <span className="sr-only">Поиск по темам и навыкам</span>
                <input
                  type="search"
                  value={query}
                  onChange={(event) => changeQuery(event.target.value)}
                  placeholder="Поиск по вопросам, навыкам и авторам"
                />
                <kbd>⌘ K</kbd>
              </label>
              <CategoryTabs
                categories={categories}
                activeId={activeCategory}
                onChange={selectCategory}
              />
            </section>

            <div className="dashboard-grid" id="hubs">
              <section className="feed-section" aria-labelledby="feed-list-title">
                <div className="feed-section__heading">
                  <div>
                    <p className="section-kicker">СВЕЖИЕ ВОПРОСЫ</p>
                    <h2 id="feed-list-title">Обсуждения в хабах</h2>
                  </div>
                  <span>
                    {nextCursor
                      ? `Показано ${posts.length}`
                      : `${posts.length} ${pluralizeRu(posts.length, "тема", "темы", "тем")}`}
                  </span>
                </div>

                <div className="feed-list" aria-live="polite" aria-busy={isLoading}>
                  {isLoading ? (
                    Array.from({ length: 3 }, (_, index) => (
                      <div className="post-skeleton" key={index} aria-hidden="true">
                        <span className="skeleton-avatar" />
                        <div><span /><span /><span /></div>
                      </div>
                    ))
                  ) : feedError ? (
                    <div className="empty-feed" role="alert">
                      <span><Icon name="search" size={28} /></span>
                      <h3>Не удалось загрузить публикации</h3>
                      <p>{feedError}</p>
                      <button type="button" onClick={retryFeed}>
                        Повторить
                      </button>
                    </div>
                  ) : posts.length > 0 ? (
                    posts.map((post) => (
                      <PostCard
                        key={post.id}
                        post={post}
                        onContact={
                          auth?.user?.id && String(post.authorId) === String(auth.user.id)
                            ? null
                            : (selectedPost) => {
                                if (!currentUser) {
                                  navigate("/login");
                                  return;
                                }
                                navigate(`/messages?userId=${encodeURIComponent(selectedPost.authorId)}`);
                              }
                        }
                      />
                    ))
                  ) : (
                    <div className="empty-feed">
                      <span><Icon name="search" size={28} /></span>
                      <h3>Публикаций по выбранным фильтрам пока нет</h3>
                      <p>Попробуйте изменить формулировку или посмотреть публикации во всех хабах.</p>
                      <button type="button" onClick={resetFilters}>Сбросить фильтры</button>
                    </div>
                  )}
                  {!isLoading && !feedError && nextCursor && (
                    <button
                      className="load-more-button"
                      type="button"
                      disabled={isLoadingMore}
                      onClick={loadMore}
                    >
                      {isLoadingMore ? "Загрузка…" : "Показать ещё"}
                    </button>
                  )}
                </div>
              </section>

              <FeedSidebar
                user={currentUser}
                skills={skills}
                activeSkill={activeSkill}
                onSkillChange={selectSkill}
                onReset={resetFilters}
              />
            </div>
          </div>
        </main>
      </div>

      <div className={notice ? "page-toast visible" : "page-toast"} role="status">
        {notice}
      </div>

      {isCreateOpen && (
        <CreatePostModal
          onClose={() => setIsCreateOpen(false)}
          onCreated={(post) => {
            setRawPosts((items) => [post, ...items]);
            setIsCreateOpen(false);
            showIntegrationNotice("Публикация создана.");
          }}
        />
      )}
    </div>
  );
}

export default MainPage;
