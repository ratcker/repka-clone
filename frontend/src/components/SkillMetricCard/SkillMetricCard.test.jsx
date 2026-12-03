import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import SkillMetricCard from "./SkillMetricCard.jsx";

afterEach(cleanup);

describe("SkillMetricCard", () => {
  it("показывает оценку и статистику навыка", () => {
    render(<SkillMetricCard skill={{ name: "UX-исследования", averageScore: 4.7, completedSessionsCount: 8, uniqueLearnersCount: 5, reviewsCount: 6 }} />);

    expect(screen.getByText("UX-исследования")).toBeInTheDocument();
    expect(screen.getByText("4.7")).toBeInTheDocument();
    expect(document.querySelector(".skill-metric-card__rating--high")).toBeInTheDocument();
    expect(screen.getByText("8 занятий · 5 учеников · 6 отзывов")).toBeInTheDocument();
  });

  it("не показывает картинку-иконку рядом с навыком", () => {
    const { container } = render(<SkillMetricCard skill={{ name: "React", averageScore: 5 }} />);
    expect(container.querySelector("img")).not.toBeInTheDocument();
  });

  it("выбирает цвет оценки по заданным порогам", () => {
    const { rerender } = render(<SkillMetricCard skill={{ name: "Навык", averageScore: 2 }} />);
    expect(document.querySelector(".skill-metric-card__rating--low")).toBeInTheDocument();

    rerender(<SkillMetricCard skill={{ name: "Навык", averageScore: 4.5 }} />);
    expect(document.querySelector(".skill-metric-card__rating--medium")).toBeInTheDocument();
  });
});
