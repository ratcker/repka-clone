import { useEffect, useRef, useState } from "react";
import {
  createPost,
  getCategories,
  getSkills,
} from "../api/postsApi";

import "./CreatePostModal.css";

function SearchableSelect({
  id,
  label,
  placeholder,
  options,
  value,
  onChange,
  disabled = false,
  loading = false,
  emptyMessage = "Ничего не найдено",
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const containerRef = useRef(null);

  const selectedOption = options.find((item) => String(item.id) === String(value)) || null;
  const normalizedQuery = query.trim().toLocaleLowerCase("ru-RU");
  const filteredOptions = normalizedQuery
    ? options.filter((item) => item.name.toLocaleLowerCase("ru-RU").includes(normalizedQuery))
    : options;

  useEffect(() => {
    function handlePointerDown(event) {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setIsOpen(false);
        setQuery("");
      }
    }

    document.addEventListener("mousedown", handlePointerDown);
    return () => document.removeEventListener("mousedown", handlePointerDown);
  }, []);

  function handleSelect(option) {
    onChange(option.id);
    setQuery("");
    setIsOpen(false);
  }

  return (
    <div className="searchable-select" ref={containerRef}>
      <label htmlFor={id}>{label}</label>
      <div className="searchable-select__control">
        <input
          id={id}
          type="text"
          role="combobox"
          aria-expanded={isOpen}
          aria-autocomplete="list"
          autoComplete="off"
          disabled={disabled}
          value={isOpen ? query : selectedOption?.name || ""}
          placeholder={selectedOption?.name || placeholder}
          onFocus={() => {
            if (!disabled) {
              setQuery("");
              setIsOpen(true);
            }
          }}
          onChange={(event) => {
            setQuery(event.target.value);
            if (!isOpen) setIsOpen(true);
          }}
        />
        <button
          type="button"
          className="searchable-select__toggle"
          aria-label={`Открыть список: ${label}`}
          disabled={disabled}
          onClick={() => {
            if (disabled) return;
            setIsOpen((prev) => {
              if (!prev) setQuery("");
              return !prev;
            });
          }}
        >
          ▾
        </button>
      </div>

      {isOpen && !disabled && (
        <div className="searchable-select__menu" role="listbox" aria-label={label}>
          {loading ? (
            <p className="searchable-select__empty">Загрузка списка…</p>
          ) : filteredOptions.length > 0 ? (
            filteredOptions.map((option) => (
              <button
                key={option.id}
                type="button"
                role="option"
                aria-selected={String(option.id) === String(value)}
                className={
                  String(option.id) === String(value)
                    ? "searchable-select__option active"
                    : "searchable-select__option"
                }
                onClick={() => handleSelect(option)}
              >
                {option.name}
              </button>
            ))
          ) : (
            <p className="searchable-select__empty">{emptyMessage}</p>
          )}
        </div>
      )}
    </div>
  );
}

function CreatePostModal({ onClose, onCreated }) {
  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [skillId, setSkillId] = useState("");
  const [content, setContent] = useState("");

  const [categories, setCategories] = useState([]);
  const [skills, setSkills] = useState([]);

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadingSkills, setLoadingSkills] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadCategories() {
      try {
        const data = await getCategories();

        if (!cancelled) {
          setCategories(
            Array.isArray(data) ? data : data?.items || []
          );
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadCategories();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!categoryId) {
      return undefined;
    }

    let cancelled = false;

    async function loadCategorySkills() {
      setLoadingSkills(true);
      try {
        const data = await getSkills({ categoryId, limit: 100 });
        if (!cancelled) {
          setSkills(data?.items || []);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
          setSkills([]);
        }
      } finally {
        if (!cancelled) {
          setLoadingSkills(false);
        }
      }
    }

    loadCategorySkills();

    return () => {
      cancelled = true;
    };
  }, [categoryId]);

  function handleCategoryChange(nextCategoryId) {
    setCategoryId(nextCategoryId);
    setSkillId("");
    setSkills([]);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");

    if (!title.trim()) {
      setError("Введите заголовок публикации");
      return;
    }

    if (!categoryId) {
      setError("Выберите хаб");
      return;
    }

    if (!skillId) {
      setError("Выберите навык из списка");
      return;
    }

    if (!content.trim()) {
      setError("Введите текст публикации");
      return;
    }

    setSubmitting(true);

    try {
      const post = await createPost({
        categoryId,
        skillId,
        title: title.trim(),
        content: content.trim(),
      });

      onCreated?.(post);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [onClose]);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="create-post-modal"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal-header">
          <h2>Создать публикацию</h2>

          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            aria-label="Закрыть"
          >
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <label>
            Заголовок
            <input
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Введите заголовок"
            />
          </label>

          <SearchableSelect
            id="post-category"
            label="Хаб"
            placeholder={loading ? "Загрузка хабов..." : "Выберите или найдите хаб"}
            options={categories}
            value={categoryId}
            onChange={handleCategoryChange}
            disabled={loading}
            loading={loading}
            emptyMessage="Подходящих хабов не найдено"
          />

          <SearchableSelect
            id="post-skill"
            label="Навык"
            placeholder={
              !categoryId
                ? "Сначала выберите хаб"
                : loadingSkills
                  ? "Загрузка навыков..."
                  : "Выберите или найдите навык"
            }
            options={skills}
            value={skillId}
            onChange={(nextSkillId) => {
              setSkillId(nextSkillId);
              setError("");
            }}
            disabled={!categoryId}
            loading={loadingSkills}
            emptyMessage="В этом хабе навыков не найдено"
          />

          <label>
            Текст публикации
            <textarea
              value={content}
              onChange={(event) => setContent(event.target.value)}
              placeholder="Опишите свой вопрос или предложение"
              rows={5}
            />
          </label>

          {error && (
            <p className="form-error">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="create-post-submit"
            disabled={submitting || loading}
          >
            {submitting ? "Отправка..." : "Опубликовать"}
          </button>
        </form>
      </div>
    </div>
  );
}

export default CreatePostModal;
