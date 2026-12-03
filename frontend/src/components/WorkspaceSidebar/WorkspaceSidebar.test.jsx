import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import WorkspaceSidebar from "./WorkspaceSidebar.jsx";

afterEach(cleanup);

describe("WorkspaceSidebar", () => {
  it("показывает разделы рабочего пространства и активный пункт", () => {
    render(<WorkspaceSidebar activeItem="Хабы" />);

    expect(
      screen.getByRole("navigation", { name: "Разделы рабочего пространства" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Хабы" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Сообщения" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Мои занятия" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "О проекте" })).toHaveAttribute("href", "/about");
    expect(screen.queryByRole("link", { name: "Каталог навыков" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Моё резюме" })).not.toBeInTheDocument();
  });
});
