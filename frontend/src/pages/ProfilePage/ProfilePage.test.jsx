import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import ProfilePage from "./ProfilePage.jsx";

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.restoreAllMocks();
});

describe("ProfilePage", () => {
  it("перенаправляет гостя с личного профиля на страницу входа", async () => {
    const navigate = vi.fn();

    render(<ProfilePage navigate={navigate} />);

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/login");
    });
    expect(screen.queryByRole("heading", { name: "Александра Петрова" })).not.toBeInTheDocument();
  });

  it("показывает профиль без постоянной роли и три вида репутации", async () => {
    localStorage.setItem("accessToken", "token-123");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const path = String(input);
      let data = { items: [] };
      if (path.endsWith("/users/me/profile")) {
        data = {
          userId: "u-1",
          displayName: "Александра Петрова",
          avatarUrl: null,
          bio: "Развиваюсь в интерфейсах",
          location: "Москва",
          skills: [{ name: "React", averageScore: 4.8, isExpertVerified: true }],
          softSkills: { averageScore: 4.7, reviewsCount: 9 },
          karma: 128,
          stats: { completedSessionsCount: 12, reviewsCount: 9, uniqueLearnersCount: 8 },
        };
      } else if (path.endsWith("/metrics")) {
        data = {
          userId: "u-1",
          completedSessionsCount: 12,
          reviewsCount: 9,
          softSkills: { value: 4.7, status: "available" },
          karma: 128,
          hardSkills: [{ name: "React", averageScore: 4.8, isExpertVerified: true }],
        };
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => data });
    });

    render(<ProfilePage />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Александра Петрова" })).toBeInTheDocument();
    });

    expect(screen.queryByText("Ментор")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Навыки и оценки" })).toBeInTheDocument();
    expect(screen.getByText("SOFT SKILLS")).toBeInTheDocument();
    expect(screen.queryByText("Коммуникация")).not.toBeInTheDocument();
    expect(screen.queryByText("Не подтверждено экспертом")).not.toBeInTheDocument();
    expect(screen.getByText("ГЛОБАЛЬНАЯ КАРМА")).toBeInTheDocument();
    expect(screen.getByText("Общая статистика")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByRole("complementary", { name: "Рабочее пространство" })).toBeInTheDocument();
    expect(screen.getByText(/завершённых занятий/)).toBeInTheDocument();
  });

  it("загружает и обновляет профиль через API (в том числе с пустым bio)", async () => {
    localStorage.setItem("accessToken", "token-123");

    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockImplementation((input, init) => {
        const path = String(input);
        let data = { items: [] };
        if (path.endsWith("/users/me/profile") && init?.method === "PATCH") {
          data = {
            userId: "u-1",
            displayName: "Алекс Петров",
            avatarUrl: null,
            bio: null,
            location: "Казань",
          };
        } else if (path.endsWith("/users/me/profile")) {
          data = {
            userId: "u-1",
            displayName: "Иван Смирнов",
            avatarUrl: null,
            bio: "",
            location: "Казань",
          };
        } else if (path.endsWith("/metrics")) {
          data = { userId: "u-1", completedSessionsCount: 0, reviewsCount: 0, karma: 0, hardSkills: [] };
        }
        return Promise.resolve({ ok: true, status: 200, json: async () => data });
      });

    render(<ProfilePage />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Иван Смирнов" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Редактировать профиль" }));
    fireEvent.change(screen.getByLabelText("Имя"), { target: { value: "Алекс Петров" } });
    fireEvent.click(screen.getByRole("button", { name: "Сохранить" }));

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Алекс Петров" })).toBeInTheDocument();
    });
    expect(screen.getByRole("status")).toHaveTextContent("Изменения профиля сохранены");
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringMatching(/\/users\/me\/profile$/),
      expect.objectContaining({ method: "PATCH" }),
    );
  });

  it("не показывает редактирование в публичном профиле и отображает «Войти» для гостя", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const path = String(input);
      let data;
      if (path.endsWith("/metrics")) {
        data = {
          userId: "u-2",
          completedSessionsCount: 12,
          reviewsCount: 8,
          softSkills: { value: 4.6, status: "available" },
          karma: 120,
          hardSkills: [{ skillId: "skill-1", skillName: "Python", averageScore: 4.8 }],
        };
      } else if (path.endsWith("/reviews")) {
        data = { items: [] };
      } else {
        data = {
          userId: "u-2",
          displayName: "Мария Соколова",
          avatarUrl: null,
          bio: "Преподаю математику",
          location: "Санкт-Петербург",
        };
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => data,
      });
    });

    render(<ProfilePage isOwnProfile={false} userId="u-2" />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Мария Соколова" })).toBeInTheDocument();
    });

    expect(screen.queryByRole("button", { name: "Редактировать профиль" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Предложить занятие" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Написать" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Войти" })).toBeInTheDocument();
    expect(screen.queryByRole("complementary", { name: "Рабочее пространство" })).not.toBeInTheDocument();
    expect(await screen.findByText("Python")).toBeInTheDocument();
    expect(screen.getByText("Преподаю математику")).toBeInTheDocument();
    expect(screen.getByText("4.6")).toBeInTheDocument();
  });

  it("показывает экран 404, если публичный профиль не найден", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: async () => ({
        error: {
          code: "USER_NOT_FOUND",
          message: "Пользователь не найден",
        },
      }),
    });

    render(<ProfilePage isOwnProfile={false} userId="missing-user" />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Пользователь не найден" })).toBeInTheDocument();
    });
    expect(screen.queryByRole("heading", { name: "Александра Петрова" })).not.toBeInTheDocument();
  });

  it("завершает локальный выход и переходит на главную при ошибке backend", async () => {
    localStorage.setItem("accessToken", "token-123");
    localStorage.setItem("refreshToken", "refresh-456");
    const navigate = vi.fn();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const path = String(input);
      if (path.endsWith("/auth/logout")) {
        return Promise.reject(new TypeError("Network error"));
      }
      if (path.endsWith("/users/me/profile")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            userId: "u-1",
            displayName: "Иван Смирнов",
            avatarUrl: null,
            bio: "Изучаю Python",
            location: "Казань",
          }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({ items: [] }) });
    });

    render(<ProfilePage navigate={navigate} />);
    await screen.findByRole("heading", { name: "Иван Смирнов" });
    fireEvent.click(screen.getByRole("button", { name: "Выйти" }));

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/");
    });
    expect(localStorage.getItem("accessToken")).toBeNull();
    expect(localStorage.getItem("refreshToken")).toBeNull();
  });
});

