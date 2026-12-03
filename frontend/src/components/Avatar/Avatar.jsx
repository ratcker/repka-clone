import { useState } from "react";
import "./avatar.css";

function getInitials(name = "") {
  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export default function Avatar({ src = "", name = "", size = 38, className = "" }) {
  // Храним именно упавший URL: при смене src картинка пробуется заново.
  const [failedUrl, setFailedUrl] = useState("");

  const url = typeof src === "string" ? src.trim() : "";
  const showImage = Boolean(url) && failedUrl !== url;

  return (
    <span
      className={`avatar ${className}`.trim()}
      style={{ "--avatar-size": `${size}px` }}
    >
      {showImage ? (
        <img
          className="avatar__image"
          src={url}
          alt=""
          width={size}
          height={size}
          decoding="async"
          referrerPolicy="no-referrer"
          onError={() => setFailedUrl(url)}
        />
      ) : (
        <span className="avatar__initials" aria-hidden="true">
          {getInitials(name)}
        </span>
      )}
    </span>
  );
}
