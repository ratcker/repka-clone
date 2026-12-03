import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import ReviewModal from "./ReviewModal.jsx";

afterEach(cleanup);

const session = { id: "session-1", topic: "Разбор UX-интервью", skillName: "UX-исследования" };

describe("ReviewModal", () => {
  it("не отправляет отзыв без трёх обязательных оценок", () => {
    render(<ReviewModal onClose={vi.fn()} onSubmit={vi.fn()} session={session} />);
    expect(screen.getByRole("button", { name: "Оставить отзыв" })).toBeDisabled();
  });

  it("отправляет три оценки и необязательный комментарий", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(<ReviewModal onClose={vi.fn()} onSubmit={onSubmit} session={session} />);

    fireEvent.click(screen.getByRole("radio", { name: "Знание предмета: 5 из 5" }));
    fireEvent.click(screen.getByRole("radio", { name: "Коммуникация: 4 из 5" }));
    fireEvent.click(screen.getByRole("radio", { name: "Результативность: 5 из 5" }));
    fireEvent.change(screen.getByLabelText(/Комментарий/), { target: { value: "Было полезно" } });
    fireEvent.click(screen.getByRole("button", { name: "Оставить отзыв" }));

    expect(onSubmit).toHaveBeenCalledWith({
      knowledgeScore: 5,
      communicationScore: 4,
      effectivenessScore: 5,
      comment: "Было полезно",
    });
  });
});
