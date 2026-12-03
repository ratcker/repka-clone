import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import AuthContext from "../../context/AuthContext.jsx";
import MainPage from "./MainPage.jsx";

const categories = [
  { id: "cat-design", name: "Дизайн" },
  { id: "cat-programming", name: "Программирование" },
];

const skills = [
  { id: "skill-ux", categoryId: "cat-design", name: "UX-исследования" },
  { id: "skill-js", categoryId: "cat-programming", name: "JavaScript" },
  { id: "skill-sql", categoryId: "cat-programming", name: "SQL" },
];

const firstPagePosts = [
  {
    id: "post-ux",
    author: { id: "user-1", displayName: "Ксения Миронова", avatarUrl: null },
    categoryId: "cat-design",
    skillId: "skill-ux",
    title: "Как вы проводите первые 15 минут UX-интервью?",
    content: "Делюсь вопросами для начала исследования.",
    commentsCount: 12,
    createdAt: "2026-11-18T12:00:00Z",
  },
  {
    id: "post-js",
    author: { id: "user-2", displayName: "Роман Белый", avatarUrl: null },
    categoryId: "cat-programming",
    skillId: "skill-js",
    title: "Разобрался с замыканиями в JavaScript — делюсь",
    content: "Собрал короткую шпаргалку с примерами.",
    commentsCount: 8,
    createdAt: "2026-11-18T11:00:00Z",
  },
];

const nextPagePost = {
  id: "post-sql",
  author: { id: "user-3", displayName: "Анна Соколова", avatarUrl: null },
  categoryId: "cat-programming",
  skillId: "skill-sql",
  title: "Почему LEFT JOIN иногда увеличивает число строк?",
  content: "Разбираю типичную ошибку при соединении таблиц.",
  commentsCount: 3,
  createdAt: "2026-11-17T18:00:00Z",
};

function jsonResponse(data, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  });
}

function installApiMock() {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
    const url = new URL(String(input), window.location.origin);

    if (url.pathname.endsWith("/categories")) {
      return jsonResponse(categories);
    }

    if (url.pathname.endsWith("/skills")) {
      return jsonResponse({ items: skills, page: { limit: 100, nextCursor: null } });
    }

    if (url.pathname.endsWith("/posts")) {
      const search = url.searchParams.get("search");
      const categoryId = url.searchParams.get("categoryId");
      const cursor = url.searchParams.get("cursor");

      if (search === "несуществующая тема") {
        return jsonResponse({ items: [], page: { limit: 6, nextCursor: null } });
      }
      if (cursor === "cursor-2") {
        return jsonResponse({ items: [nextPagePost], page: { limit: 6, nextCursor: null } });
      }
      if (categoryId === "cat-programming") {
        return jsonResponse({
          items: [firstPagePosts[1]],
          page: { limit: 6, nextCursor: null },
        });
      }
      return jsonResponse({
        items: firstPagePosts,
        page: { limit: 6, nextCursor: "cursor-2" },
      });
    }

    return jsonResponse({ message: "Unexpected request" }, 404);
  });
}

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  vi.restoreAllMocks();
});

function renderMainPage(authValue = null) {
  installApiMock();
  render(
    <MemoryRouter>
      <AuthContext.Provider value={authValue}>
        <MainPage />
      </AuthContext.Provider>
    </MemoryRouter>,
  );
}

describe("MainPage", () => {
  it("загружает ленту и передаёт выбранный хаб в API", async () => {
    renderMainPage();

    expect(await screen.findByText(firstPagePosts[0].title)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Программирование" }));

    expect(await screen.findByText(firstPagePosts[1].title)).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByText(firstPagePosts[0].title)).not.toBeInTheDocument());
    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringMatching(/^\/api\/v1\/posts\?.*categoryId=cat-programming/),
      expect.any(Object),
    );
  });

  it("показывает понятное пустое состояние для запроса без результатов", async () => {
    renderMainPage();
    await screen.findByText(firstPagePosts[0].title);

    fireEvent.change(screen.getByRole("searchbox"), {
      target: { value: "несуществующая тема" },
    });

    expect(await screen.findByText("Публикаций по выбранным фильтрам пока нет")).toBeInTheDocument();
    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringContaining("search=%D0%BD%D0%B5%D1%81%D1%83%D1%89%D0%B5%D1%81%D1%82%D0%B2%D1%83%D1%8E%D1%89%D0%B0%D1%8F+%D1%82%D0%B5%D0%BC%D0%B0"),
      expect.any(Object),
    );
    fireEvent.click(screen.getByRole("button", { name: "Сбросить фильтры" }));
    expect(await screen.findByText(firstPagePosts[0].title)).toBeInTheDocument();
  });

  it("не показывает левое рабочее меню гостю", async () => {
    renderMainPage();

    await screen.findByText(firstPagePosts[0].title);
    expect(
      screen.queryByRole("complementary", { name: "Рабочее пространство" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: "Дополнительная информация" }),
    ).toBeInTheDocument();
  });

  it("предлагает гостю войти перед созданием вопроса", async () => {
    renderMainPage();

    expect(
      await screen.findByRole("button", { name: "Войти, чтобы задать вопрос" }),
    ).toBeInTheDocument();
  });

  it("показывает гостю вход и регистрацию", async () => {
    renderMainPage();

    expect(await screen.findByRole("link", { name: "Войти" })).toHaveAttribute("href", "/login");
    expect(screen.getByRole("link", { name: "Зарегистрироваться" })).toHaveAttribute(
      "href",
      "/register",
    );
  });

  it("не показывает гостевые действия во время восстановления авторизации", async () => {
    renderMainPage({ isLoading: true, user: null, isAuthenticated: true });

    expect(await screen.findByText("Проверяем вход…", { selector: "[role='status']" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Войти" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Зарегистрироваться" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Проверяем вход…" })).toBeDisabled();
  });

  it("подгружает следующую страницу ленты по cursor", async () => {
    renderMainPage();

    expect(await screen.findByRole("button", { name: "Показать ещё" })).toBeInTheDocument();
    expect(screen.queryByText(nextPagePost.title)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Показать ещё" }));

    expect(await screen.findByText(nextPagePost.title)).toBeInTheDocument();
    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringContaining("cursor=cursor-2"),
      expect.any(Object),
    );
  });
});
