import { useState } from "react";
import "./ReviewModal.css";

const CRITERIA = [
  ["knowledgeScore", "Знание предмета"],
  ["communicationScore", "Коммуникация"],
  ["effectivenessScore", "Результативность"],
];

function ReviewModal({ onClose, onSubmit, session }) {
  const [values, setValues] = useState({ knowledgeScore: 0, communicationScore: 0, effectivenessScore: 0, comment: "" });
  const [isSaving, setIsSaving] = useState(false);
  const isComplete = CRITERIA.every(([key]) => values[key] > 0);

  async function submit(event) {
    event.preventDefault();
    if (!isComplete || isSaving) return;
    setIsSaving(true);
    await onSubmit(values);
    setIsSaving(false);
  }

  return (
    <div className="review-modal-overlay" onMouseDown={onClose}>
      <form className="review-modal" onMouseDown={(event) => event.stopPropagation()} onSubmit={submit}>
        <div className="review-modal__header">
          <div><p>ОТЗЫВ О ЗАНЯТИИ</p><h2>{session.topic}</h2></div>
          <button aria-label="Закрыть" onClick={onClose} type="button">×</button>
        </div>
        <span className="review-modal__skill">{session.skill?.name || session.skillName || "Навык не указан"}</span>
        {CRITERIA.map(([key, label]) => (
          <fieldset className="review-rating" key={key}>
            <legend>{label}</legend>
            <div aria-label={label} className="review-rating__stars" role="radiogroup">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  aria-checked={values[key] === value}
                  aria-label={`${label}: ${value} из 5`}
                  className={value <= values[key] ? "selected" : ""}
                  key={value}
                  onClick={() => setValues((current) => ({ ...current, [key]: value }))}
                  role="radio"
                  type="button"
                >★</button>
              ))}
            </div>
          </fieldset>
        ))}
        <label className="review-comment">Комментарий<textarea maxLength={1000} onChange={(event) => setValues((current) => ({ ...current, comment: event.target.value }))} placeholder="Что было полезно на занятии?" value={values.comment} /></label>
        <div className="review-modal__footer"><button className="quiet" onClick={onClose} type="button">Отмена</button><button disabled={!isComplete || isSaving} type="submit">{isSaving ? "Отправляем…" : "Оставить отзыв"}</button></div>
      </form>
    </div>
  );
}

export default ReviewModal;
