import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import SiteHeader from "./SiteHeader.jsx";

afterEach(cleanup);

describe("SiteHeader", () => {
  it("показывает гостевую ссылку входа", () => {
    render(<SiteHeader />);

    expect(screen.getByRole("link", { name: "Войти" })).toBeInTheDocument();
  });

  it("ведёт гостя на страницу о проекте и показывает метку бета", () => {
    render(<SiteHeader />);

    expect(screen.getByRole("link", { name: "Репка — на главную" })).toHaveAttribute("href", "/about");
    expect(screen.getByText("бета")).toBeInTheDocument();
  });

  it("ведёт авторизованного пользователя в хабы", () => {
    render(<SiteHeader user={{ displayName: "Иван Петров" }} />);

    expect(screen.getByRole("link", { name: "Репка — на главную" })).toHaveAttribute("href", "/hubs");
  });

  it("показывает имя пользователя, инициалы и мобильную навигацию", () => {
    render(
      <SiteHeader
        user={{ displayName: "Александра Петрова", avatarUrl: "" }}
      />,
    );

    expect(
      screen.getByRole("link", { name: "Профиль: Александра Петрова" }),
    ).toBeInTheDocument();
    expect(screen.getByText("АП")).toBeInTheDocument();
    const mobileNav = screen.getByRole("navigation", { name: "Мобильная навигация" });
    expect(mobileNav).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Сообщения" })).toHaveAttribute("href", "/messages");
    expect(screen.getByRole("link", { name: "Занятия" })).toHaveAttribute("href", "/sessions");
  });

  it("вызывает переданный обработчик выхода", () => {
    const onLogout = vi.fn();
    render(<SiteHeader user={{ displayName: "Иван Петров" }} onLogout={onLogout} />);

    fireEvent.click(screen.getByRole("button", { name: "Выйти" }));
    expect(onLogout).toHaveBeenCalledOnce();
  });

  it("показывает содержимое слота действий вместо блока пользователя", () => {
    render(
      <SiteHeader>
        <span>слот действий</span>
      </SiteHeader>,
    );

    expect(screen.getByText("слот действий")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Войти" })).not.toBeInTheDocument();
  });
});
