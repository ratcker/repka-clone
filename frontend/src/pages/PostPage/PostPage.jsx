import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { getPost } from "../../api/postsApi.js";

import {
  getPostComments,
  createComment,
  deleteComment,
  addCommentReaction,
  removeCommentReaction,
} from "../../api/commentsApi.js";

import CommentCard from "../../components/CommentCard/CommentCard.jsx";
import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import WorkspaceSidebar from "../../components/WorkspaceSidebar/WorkspaceSidebar.jsx";
import Avatar from "../../components/Avatar/Avatar.jsx";

import { useAuth } from "../../context/AuthContext.jsx";

import "./PostPage.css";


function formatDate(dateString) {
  if (!dateString) return "";

  return new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(dateString));
}


function PostPage() {
  const { postId } = useParams();
  const navigate = useNavigate();
  const auth = useAuth();

  const [post, setPost] = useState(null);
  const [comments, setComments] = useState([]);

  const [commentText, setCommentText] = useState("");
  const [replyTo, setReplyTo] = useState(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isSending, setIsSending] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const currentUser = auth?.user;
  const isAuthenticated = Boolean(auth?.isAuthenticated);

  async function handleLogout() {
    try {
      await auth?.logout?.();
    } finally {
      navigate("/about");
    }
  }

  const headerUser = currentUser
    ? {
        displayName:
          currentUser.displayName || currentUser.email,
        avatarUrl: currentUser.avatarUrl,
      }
    : null;


  // Загружаем публикацию и комментарии
  useEffect(() => {
    let cancelled = false;

    async function loadPage() {
      setIsLoading(true);
      setError("");

      try {
        const [postResult, commentsResult] =
          await Promise.allSettled([
            getPost(postId),
            getPostComments(postId),
          ]);

        if (cancelled) return;

        if (postResult.status === "fulfilled") {
          setPost(postResult.value);
        } else {
          setError(
            postResult.reason?.message ||
              "Не удалось загрузить публикацию."
          );
        }

        if (commentsResult.status === "fulfilled") {
          setComments(commentsResult.value);
        } else {
          setError((previous) =>
            previous ||
            commentsResult.reason?.message ||
            "Не удалось загрузить комментарии."
          );
        }

      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    loadPage();

    return () => {
      cancelled = true;
    };
  }, [postId]);


  // Отправляем комментарий или ответ
  async function handleSubmitComment(event) {
    event.preventDefault();

    const content = commentText.trim();

    if (!content) {
      setNotice("Напишите текст комментария.");
      return;
    }

    if (!isAuthenticated) {
      setNotice("Войдите в аккаунт, чтобы отвечать.");
      return;
    }

    setIsSending(true);
    setNotice("");

    try {
      const createdComment = await createComment(postId, {
        content,
        parentId: replyTo?.id || null,
      });

      const newComment = {
        ...createdComment,
        author: {
          id: currentUser?.id,
          displayName:
            currentUser?.displayName ||
            currentUser?.email ||
            "Вы",
          avatarUrl: currentUser?.avatarUrl || null,
        },
      };

      setComments((previous) => [
        ...previous,
        newComment,
      ]);

      setCommentText("");
      setReplyTo(null);

      setNotice("Ответ успешно опубликован.");

      setPost((previous) =>
        previous
          ? {
              ...previous,
              commentsCount:
                (previous.commentsCount || 0) + 1,
            }
          : previous
      );

    } catch (err) {
      setNotice(
        err.message || "Не удалось отправить комментарий."
      );
    } finally {
      setIsSending(false);
    }
  }


  // Удаляем свой комментарий
  async function handleDeleteComment(commentId) {
    const confirmed = window.confirm(
      "Вы действительно хотите удалить этот комментарий?"
    );

    if (!confirmed) return;

    try {
      await deleteComment(commentId);

      const updatedComments = await getPostComments(postId);
      setComments(updatedComments);

      setNotice("Комментарий удалён.");

      setPost((previous) =>
        previous
          ? {
              ...previous,
              commentsCount: Math.max(
                0,
                (previous.commentsCount || 0) - 1
              ),
            }
          : previous
      );

    } catch (err) {
      setNotice(
        err.message || "Не удалось удалить комментарий."
      );
    }
  }


  // Начинаем ответ на комментарий
  function handleReply(comment) {
    if (!isAuthenticated) {
      setNotice("Войдите в аккаунт, чтобы отвечать.");
      return;
    }

    setReplyTo(comment);

    document
      .getElementById("comment-form")
      ?.scrollIntoView({
        behavior: "smooth",
        block: "center",
      });
  }


  // Ставим или убираем реакцию
  async function handleReaction(comment) {
    if (!isAuthenticated) {
      setNotice("Войдите, чтобы отметить комментарий.");
      return;
    }

    const authorId =
      comment.author?.id || comment.authorId;

    if (authorId === currentUser?.id) {
      setNotice(
        "Нельзя отметить собственный комментарий."
      );
      return;
    }

    try {
      const updated = comment.isReacted
        ? await removeCommentReaction(comment.id)
        : await addCommentReaction(comment.id);

      setComments((previous) =>
        previous.map((item) => {
          if (item.id !== comment.id) return item;
          const nextIsReacted = !comment.isReacted;
          const currentCount = item.reactionsCount ?? item.reactions ?? 0;
          const nextCount =
            typeof updated?.reactionsCount === "number"
              ? updated.reactionsCount
              : Math.max(0, currentCount + (nextIsReacted ? 1 : -1));
          return {
            ...item,
            ...(updated || {}),
            reactionsCount: nextCount,
            isReacted: nextIsReacted,
          };
        })
      );

    } catch (err) {
      setNotice(
        err.message || "Не удалось обновить реакцию."
      );
    }
  }


  // Экран загрузки
  if (isLoading) {
    return (
      <div className="post-page">
        <SiteHeader user={headerUser} onLogout={handleLogout} />
        <div className="post-page__loading">
          Загружаем публикацию...
        </div>
      </div>
    );
  }


  // Если публикация не найдена
  if (!post) {
    return (
      <div className="post-page">
        <SiteHeader user={headerUser} onLogout={handleLogout} />

        <div className="post-page__missing">
          <h1>Публикация не найдена</h1>

          <p>
            Возможно, публикация была удалена
            или ссылка указана неправильно.
          </p>

          <Link to="/hubs">
            Вернуться в хабы
          </Link>
        </div>
      </div>
    );
  }


  const author = post.author || {};

  const authorName =
    author.displayName || "Неизвестный пользователь";

  const categoryName =
    post.category?.name || "Хаб";

  const skillTags = Array.isArray(post.tags)
    ? post.tags
    : [];

  const currentUserId = currentUser?.id;


  return (
    <div className="post-page">

      <SiteHeader user={headerUser} onLogout={handleLogout} />

      <div className="post-page__layout">

        {isAuthenticated && <WorkspaceSidebar activeItem="Хабы" />}

        <main className="post-page__main">

          <div className="post-page__breadcrumbs">
            <Link to="/hubs">Хабы</Link>
            <span>/</span>
            <span>{categoryName}</span>
            <span>/</span>
            <span>Вопрос</span>
          </div>


          {/* Информация о публикации */}
          <article className="post-page__post">

            <div className="post-page__tags">

              <span className="post-page__tag">
                {categoryName}
              </span>

              {skillTags.map((tag) => (
                <span
                  className="post-page__tag"
                  key={tag.id}
                >
                  {tag.name}
                </span>
              ))}

            </div>


            <h1>{post.title}</h1>


            <div className="post-page__author">

              {author.id ? (
                <Link to={`/users/${author.id}`} aria-label={`Профиль: ${authorName}`}>
                  <Avatar
                    src={author.avatarUrl}
                    name={authorName}
                    size={38}
                  />
                </Link>
              ) : (
                <Avatar
                  src={author.avatarUrl}
                  name={authorName}
                  size={38}
                />
              )}

              <div className="post-page__author-info">

                <Link to={`/users/${author.id}`}>
                  {authorName}
                </Link>

                <span>
                  {formatDate(post.createdAt)}
                  {" · "}
                  {post.commentsCount || 0} комментариев
                </span>

              </div>

            </div>


            <div className="post-page__content">
              {post.content}
            </div>


            {author.id &&
              (!isAuthenticated ||
                String(currentUserId) !== String(author.id)) && (
                <div className="post-page__post-actions">
                  <Link
                    className="post-page__button post-page__button--yellow"
                    to={
                      isAuthenticated
                        ? `/messages?userId=${encodeURIComponent(author.id)}`
                        : "/login"
                    }
                  >
                    Написать автору
                  </Link>
                </div>
              )}

          </article>


          {/* Список комментариев */}
          <section
            className="post-page__comments"
            aria-labelledby="comments-title"
          >

            <div className="post-page__comments-heading">

              <div>
                <p className="post-page__section-kicker">
                  ОБСУЖДЕНИЕ
                </p>

                <h2 id="comments-title">
                  Ответы · {comments.length}
                </h2>
              </div>

            </div>


            {error && (
              <div
                className="post-page__error"
                role="alert"
              >
                {error}
              </div>
            )}


            {comments.length === 0 ? (
              <div className="post-page__empty">
                Пока никто не оставил ответ.
                Будьте первым!
              </div>
            ) : (
              <div className="post-page__comment-list">

                {comments.map((comment) => {
                  const commentAuthorId = comment.author?.id || comment.authorId;
                  return (
                    <CommentCard
                      key={comment.id}
                      comment={comment}
                      currentUserId={currentUserId}
                      disabled={
                        !isAuthenticated ||
                        comment.author?.id === currentUserId ||
                        comment.authorId === currentUserId
                      }
                      onReply={() =>
                        handleReply(comment)
                      }
                      onContact={
                        commentAuthorId
                          ? () =>
                              navigate(
                                isAuthenticated
                                  ? `/messages?userId=${encodeURIComponent(commentAuthorId)}`
                                  : "/login",
                              )
                          : undefined
                      }
                      onDelete={() =>
                        handleDeleteComment(comment.id)
                      }
                      onToggleReaction={() =>
                        handleReaction(comment)
                      }
                    />
                  );
                })}

              </div>
            )}

          </section>


          {/* Форма ответа */}
          <section
            className="post-page__reply"
            id="comment-form"
          >

            <h2>Поделитесь своим решением</h2>


            {isAuthenticated ? (

              <form onSubmit={handleSubmitComment}>

                {replyTo && (
                  <div className="post-page__reply-target">

                    <span>
                      Ответ для:{" "}
                      <strong>
                        {replyTo.author?.displayName ||
                          "пользователя"}
                      </strong>
                    </span>

                    <button
                      type="button"
                      onClick={() => setReplyTo(null)}
                    >
                      Отменить
                    </button>

                  </div>
                )}


                <textarea
                  value={commentText}
                  onChange={(event) =>
                    setCommentText(event.target.value)
                  }
                  placeholder="Напишите ответ. Пример и объяснение помогут больше, чем готовый код."
                  rows={4}
                  maxLength={5000}
                  required
                />


                <div className="post-page__reply-footer">

                  <button
                    type="submit"
                    className="post-page__button post-page__button--yellow"
                    disabled={
                      isSending || !commentText.trim()
                    }
                  >
                    {isSending
                      ? "Отправка..."
                      : "Ответить"}
                  </button>

                  <span>
                    {commentText.length}/5000
                  </span>

                </div>

              </form>

            ) : (

              <div className="post-page__guest">

                <p>
                  Чтобы участвовать в обсуждении,
                  необходимо войти в аккаунт.
                </p>

                <Link to="/login">Войти</Link>

                <span>или</span>

                <Link to="/register">
                  Зарегистрироваться
                </Link>

              </div>

            )}

          </section>

        </main>


        {/* Правая панель */}
        <aside className="post-page__right">

          <section className="post-page__side-card post-page__offer">

            <span className="post-page__side-icon">
              ◫
            </span>

            <h3>Разобрать на практике?</h3>

            <p>
              Напишите автору вопроса или участнику из
              комментариев: сначала договоритесь об удобном
              времени в переписке, а затем оформите занятие
              прямо в чате.
            </p>

            {author.id &&
              (!isAuthenticated ||
                String(currentUserId) !== String(author.id)) && (
                <Link
                  to={
                    isAuthenticated
                      ? `/messages?userId=${encodeURIComponent(author.id)}`
                      : "/login"
                  }
                  className="post-page__button post-page__button--yellow"
                >
                  Написать автору
                </Link>
              )}

            <small>
              Переписка откроется после согласия
              второго участника.
            </small>

          </section>


          <section className="post-page__related">

            <h3>Ещё по теме</h3>

            <Link to="/hubs">
              Вернуться к публикациям хаба
            </Link>

            <Link to="/hubs">
              Посмотреть другие обсуждения
            </Link>

          </section>


          <button
            type="button"
            className="post-page__report"
            onClick={() =>
              setNotice(
                "Функция жалобы пока не подключена."
              )
            }
          >
            ⚑ Пожаловаться на вопрос
          </button>

        </aside>

      </div>


      {notice && (
        <div
          className="post-page__toast"
          role="status"
        >
          <span>{notice}</span>

          <button
            type="button"
            onClick={() => setNotice("")}
            aria-label="Закрыть уведомление"
          >
            ×
          </button>
        </div>
      )}
    </div>
  );
}

export default PostPage;
