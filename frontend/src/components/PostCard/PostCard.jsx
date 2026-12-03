import { Link } from "react-router-dom";
import Icon from "../ui/Icon.jsx";

function formatRepliesLabel(count) {
  const n = Number(count) || 0;
  const mod100 = n % 100;
  if (mod100 >= 11 && mod100 <= 14) return `${n} ответов`;
  const mod10 = n % 10;
  if (mod10 === 1) return `${n} ответ`;
  if (mod10 >= 2 && mod10 <= 4) return `${n} ответа`;
  return `${n} ответов`;
}

function PostCard({ post, onContact }) {
  return (
    <article className="feed-card">
      <div className="post-author-row">
        <Link className={`post-avatar tone-${post.tone}`} to={`/users/${post.authorId}`} aria-label={`Профиль ${post.author}`}>
          {post.avatarUrl ? <img src={post.avatarUrl} alt="" /> : post.initials}
        </Link>
        <div className="post-author-copy">
          <Link to={`/users/${post.authorId}`}>{post.author}</Link>
          <span>{post.time}</span>
        </div>
      </div>

      <div className="post-tags">
        <span>{post.category}</span>
        <span>{post.skill}</span>
      </div>

      <h3>{post.title}</h3>
      <p>{post.excerpt}</p>

      <div className="post-card-footer">
        <span className="comment-count"><Icon name="chat" size={17} /> {formatRepliesLabel(post.comments)}</span>
        {onContact && <button type="button" onClick={() => onContact(post)}>Написать автору</button>}
        <Link className="open-post-link" to={`/posts/${post.id}`}>
          Открыть обсуждение <Icon name="arrow" size={17} />
        </Link>
      </div>
    </article>
  );
}

export default PostCard;
