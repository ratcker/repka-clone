import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import PostPage from "./PostPage.jsx";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function response(data, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  });
}

describe("PostPage", () => {
  it("загружает реальную публикацию и комментарии через API", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const path = new URL(String(input), window.location.origin).pathname;
      if (path.endsWith("/posts/post-1")) {
        return response({
          id: "post-1",
          title: "Публикация из базы",
          content: "Полный текст публикации",
          author: { id: "user-1", displayName: "Иван Петров" },
          category: { id: "cat-1", name: "Программирование" },
          tags: [{ id: "skill-1", name: "Python" }],
        });
      }
      if (path.endsWith("/posts/post-1/comments")) {
        return response({
          items: [{
            id: "comment-1",
            author: { id: "user-2", displayName: "Мария" },
            content: "Комментарий из базы",
            reactionsCount: 0,
            createdAt: "2026-11-19T12:00:00Z",
          }],
        });
      }
      return response({}, 404);
    });

    render(
      <MemoryRouter initialEntries={["/posts/post-1"]}>
        <Routes><Route path="/posts/:postId" element={<PostPage />} /></Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByRole("heading", { name: "Публикация из базы" })).toBeInTheDocument();
    expect(screen.getByText("Комментарий из базы")).toBeInTheDocument();
    expect(screen.queryByText("Обсуждение не найдено")).not.toBeInTheDocument();
  });
});
