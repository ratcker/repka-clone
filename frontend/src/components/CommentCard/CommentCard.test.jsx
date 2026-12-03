import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import CommentCard from "./CommentCard.jsx";

afterEach(cleanup);

const comment = { id: "comment-1", authorName: "Мария Орехова", initials: "МО", createdAt: "2026-11-18T12:00:00Z", text: "Полезный ответ", reactionsCount: 3, isReacted: false };

describe("CommentCard", () => {
  it("показывает счётчик и передаёт действие реакции", () => {
    const onToggleReaction = vi.fn();
    render(<CommentCard comment={comment} disabled={false} onToggleReaction={onToggleReaction} />);
    fireEvent.click(screen.getByRole("button", { name: /\+Репка 3/ }));
    expect(onToggleReaction).toHaveBeenCalledOnce();
  });

  it("блокирует реакцию, когда действие недоступно", () => {
    render(<CommentCard comment={comment} disabled onToggleReaction={vi.fn()} />);
    expect(screen.getByRole("button", { name: /\+Репка 3/ })).toBeDisabled();
  });
});
