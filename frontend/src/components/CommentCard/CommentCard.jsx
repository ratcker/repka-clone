import { Link, useInRouterContext } from "react-router-dom";
import Avatar from "../Avatar/Avatar.jsx";
import Logo from "../Logo/Logo.jsx";
import "./CommentCard.css";

function formatDate(dateString) {
  if (!dateString) return "";

  return new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(dateString));
}

function CommentCard({
  comment,
  currentUserId,
  onReply,
  onContact,
  onDelete,
  onToggleReaction,
  disabled = false,
}) {
  const inRouter = useInRouterContext();
  const author = comment.author || {};
  const authorId = author.id || comment.authorId;

  const authorName =
    author.displayName ||
    comment.authorName ||
    "Пользователь";

  const isOwnComment =
    Boolean(currentUserId) &&
    (author.id === currentUserId ||
      comment.authorId === currentUserId);

  const isDeleted = comment.status === "deleted";

  const commentText = comment.content || comment.text;
  const profilePath = authorId ? `/users/${encodeURIComponent(authorId)}` : null;

  const avatarNode = (
    <Avatar
      src={author.avatarUrl}
      name={authorName}
      size={34}
      className="comment-card__avatar"
    />
  );

  return (
    <article
      className={`comment-card ${
        comment.parentId ? "comment-card--reply" : ""
      }`}
    >
      {profilePath ? (
        inRouter ? (
          <Link
            className="comment-card__avatar-link"
            to={profilePath}
            aria-label={`Профиль: ${authorName}`}
          >
            {avatarNode}
          </Link>
        ) : (
          <a
            className="comment-card__avatar-link"
            href={profilePath}
            aria-label={`Профиль: ${authorName}`}
          >
            {avatarNode}
          </a>
        )
      ) : (
        avatarNode
      )}

      <div className="comment-card__content">

        <div className="comment-card__meta">
          <strong>
            {profilePath ? (
              inRouter ? (
                <Link to={profilePath}>{authorName}</Link>
              ) : (
                <a href={profilePath}>{authorName}</a>
              )
            ) : (
              authorName
            )}
          </strong>
          <time>{formatDate(comment.createdAt)}</time>
        </div>

        {isDeleted ? (
          <p className="comment-card__deleted">
            Комментарий удалён
          </p>
        ) : (
          <p className="comment-card__text">
            {commentText}
          </p>
        )}

        {!isDeleted && (
          <div className="comment-card__actions">

            <button
              type="button"
              className={`comment-card__action comment-card__reaction ${
                comment.isReacted ? "active" : ""
              }`}
              onClick={onToggleReaction}
              disabled={disabled}
              aria-pressed={Boolean(comment.isReacted)}
              title="Отметить ответ репкой (+к карме автора)"
            >
              <Logo size={15} className="comment-card__turnip" /> +Репка <span>{comment.reactionsCount ?? comment.reactions ?? 0}</span>
            </button>

            <button
              type="button"
              className="comment-card__action"
              onClick={onReply}
            >
              Ответить
            </button>

            {!isOwnComment && onContact && (
              <button
                type="button"
                className="comment-card__action"
                onClick={onContact}
              >
                Написать
              </button>
            )}

            {isOwnComment && (
              <button
                type="button"
                className="comment-card__action comment-card__delete"
                onClick={onDelete}
              >
                Удалить
              </button>
            )}

          </div>
        )}

      </div>
    </article>
  );
}

export default CommentCard;
