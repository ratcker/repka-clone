"""Скрипт начального наполнения базы данных (Seed Data).

Заполняет справочники категорий (хабов) и профессиональных навыков,
тестовых пользователей с профилями, демонстрационные публикации и комментарии.
Запуск:
    cd backend && python -m scripts.seed_data
"""

from __future__ import annotations

import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.comment import Comment
    from app.models.hub_post import HubPost
    from app.models.skill_tag import SkillTag
    from app.models.user import User
    from app.models.conversation import Conversation
    from app.models.session import Session

SEED_DATA: dict[str, dict] = {
    "Программирование": {
        "description": "Разработка программного обеспечения, алгоритмы, веб-технологии и базы данных.",
        "skills": [
            ("Python", "Разработка на Python, скрипты, бэкенд и автоматизация"),
            ("JavaScript", "Разработка веб-приложений на JavaScript/TypeScript"),
            ("SQL", "Реляционные базы данных, написание сложных запросов и проектирование схем"),
            ("C++", "Системное и высокопроизводительное программирование"),
            (
                "Алгоритмы и структуры данных",
                "Теория алгоритмов, оценка сложности и решение олимпиадных задач",
            ),
            ("Веб-разработка", "Создание веб-приложений, API и архитектура клиент-сервер"),
            ("Go", "Микросервисная разработка на Golang"),
            ("Docker", "Контейнеризация и оркестрация приложений"),
            ("Git", "Контроль версий, ветвление и командная работа"),
        ],
    },
    "Математика": {
        "description": "Фундаментальная и прикладная математика для анализа данных и алгоритмов.",
        "skills": [
            ("Линейная алгебра", "Векторные пространства, матрицы, преобразования и разложения"),
            ("Дискретная математика", "Теория графов, комбинаторика, математическая логика"),
            ("Математический анализ", "Дифференциальное и интегральное исчисление"),
            ("Теория вероятностей", "Случайные величины, распределения, матстатистика"),
            ("Дифференциальные уравнения", "ОДУ, численные методы и моделирование"),
        ],
    },
    "Иностранные языки": {
        "description": "Изучение иностранных языков, грамматика, разговорная практика и технический перевод.",
        "skills": [
            (
                "Английский язык",
                "Свободное общение, преодоление языкового барьера, произношение",
            ),
            (
                "Технический английский",
                "Чтение технической документации, профессиональная переписка и интервью",
            ),
            ("Немецкий язык", "Общий немецкий, грамматика и разговорные клубы"),
            ("Китайский язык", "Иероглифика, тональности, базовый разговорный китайский"),
            ("Французский язык", "Грамматика, лексика и базовое общение"),
            ("Испанский язык", "Разговорный испанский и основы грамматики"),
        ],
    },
    "Дизайн": {
        "description": "Продуктовый дизайн, проектирование пользовательских интерфейсов и визуальные коммуникации.",
        "skills": [
            (
                "UI/UX дизайн",
                "Проектирование пользовательского опыта и прототипирование интерфейсов",
            ),
            ("Figma", "Работа с компонентами, Auto Layout, вариантами и дизайн-системами"),
            ("Графический дизайн", "Композиция, типографика, айдентика и брендинг"),
            ("Дизайн-системы", "Создание и поддержка масштабируемых дизайн-систем"),
            ("Веб-дизайн", "Адаптивный дизайн сайтов и посадочных страниц"),
        ],
    },
    "Аналитика данных": {
        "description": "Data Science, машинное обучение, статистический анализ и визуализация данных.",
        "skills": [
            ("Pandas/NumPy", "Обработка, очистка и манипуляция структурированными данными"),
            ("Визуализация данных", "Построение дашбордов, Matplotlib, Seaborn, Tableau/PowerBI"),
            ("Машинное обучение", "Классическое машинное обучение, регрессия, Scikit-learn"),
            ("SQL для анализа данных", "Оконные функции, агрегаты, когортный анализ"),
            ("A/B тестирование", "Дизайн экспериментов, проверка статистических гипотез"),
        ],
    },
    "Другое": {
        "description": "Общие учебные вопросы и темы, не вошедшие в основные направления.",
        "skills": [
            ("Другое", "Общая тема без привязки к узкому навыку"),
        ],
    },
}


SEED_USERS: list[dict[str, str]] = [
    {
        "email": "alex.python@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Алексей Соколов",
        "avatar_url": "/avatars/alex.svg",
        "bio": "Backend-разработчик (Python, FastAPI, PostgreSQL). Помогаю с архитектурой API и SQL.",
        "location": "Москва",
    },
    {
        "email": "maria.math@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Мария Волкова",
        "avatar_url": "/avatars/maria.svg",
        "bio": "Преподаватель высшей математики. Разбираю линейную алгебру, матан и теорвер.",
        "location": "Санкт-Петербург",
    },
    {
        "email": "elena.lang@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Елена Смирнова",
        "avatar_url": "/avatars/elena.svg",
        "bio": "Преподаватель английского и немецкого языков. Готовлю к тех-интервью.",
        "location": "Казань",
    },
    {
        "email": "dmitry.design@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Дмитрий Орлов",
        "avatar_url": "/avatars/dmitry.svg",
        "bio": "Продуктовый и UI/UX дизайнер. Делаю дизайн-системы в Figma и провожу ревью.",
        "location": "Новосибирск",
    },
    {
        "email": "ivan.data@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Иван Кузнецов",
        "avatar_url": "/avatars/ivan.svg",
        "bio": "Data Analyst и ML Engineer. Практика Pandas, A/B-тестов и классического ML.",
        "location": "Екатеринбург",
    },
    {
        "email": "olga.frontend@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Ольга Морозова",
        "bio": "Frontend-разработчик (JavaScript, TypeScript, React). Помогаю с архитектурой UI и тестами.",
        "location": "Москва",
    },
    {
        "email": "sergey.devops@mentorproof.demo",
        "password": "12345678",
        "role": "user",
        "display_name": "Сергей Новиков",
        "bio": "DevOps-инженер. Настраиваю Docker, CI/CD, Git-воркфлоу и мониторинг.",
        "location": "Санкт-Петербург",
    },
]

SEED_POSTS: list[dict[str, str]] = [
    {
        "author_email": "alex.python@mentorproof.demo",
        "category": "Программирование",
        "skill": "Python",
        "title": "Как правильно обрабатывать ошибки в asyncio.TaskGroup и asyncio.gather?",
        "content": (
            "Разбираю переход с asyncio.gather на asyncio.TaskGroup в Python 3.12. "
            "Интересует, в каких сценариях лучше использовать ExceptionGroup, а где "
            "удобнее gather(return_exceptions=True), чтобы падение одной корутины "
            "не отменяло остальные задачи."
        ),
    },
    {
        "author_email": "ivan.data@mentorproof.demo",
        "category": "Программирование",
        "skill": "SQL",
        "title": "Оптимизация медленного JOIN по таблице событий в PostgreSQL",
        "content": (
            "Есть таблица событий на 20 млн строк и справочник пользователей. Запрос с "
            "фильтром по дате и сортировкой уходит в Seq Scan. Поможет ли составной "
            "индекс (category_id, created_at) или лучше переписать через CTE и подзапрос?"
        ),
    },
    {
        "author_email": "alex.python@mentorproof.demo",
        "category": "Программирование",
        "skill": "Алгоритмы и структуры данных",
        "title": "Поиск цикла в ориентированном графе: три цвета DFS против Кана",
        "content": (
            "Готовлюсь к алгоритмическому собеседованию и сравниваю два подхода к "
            "проверке графа зависимостей на ацикличность (DAG). В каких случаях алгоритм "
            "Кана (топологическая сортировка через степени входа) оказывается нагляднее DFS?"
        ),
    },
    {
        "author_email": "maria.math@mentorproof.demo",
        "category": "Математика",
        "skill": "Линейная алгебра",
        "title": "Геометрический смысл собственных значений и SVD-разложения",
        "content": (
            "Многие запоминают формулу A*v = lambda*v механически, но теряются при "
            "переходе к сингулярному разложению (SVD). Давайте разберём на примере "
            "преобразования единичной окружности в эллипс: куда переходят главные оси?"
        ),
    },
    {
        "author_email": "maria.math@mentorproof.demo",
        "category": "Математика",
        "skill": "Теория вероятностей",
        "title": "Разбор задачи по формуле Байеса: ложноположительные тесты",
        "content": (
            "Классическая задача: точность теста 99%, а доля явления в популяции — 0.5%. "
            "Почему при положительном результате реальная вероятность оказывается ниже 35%? "
            "Предлагаю обсудить интуитивное объяснение через дерево вероятностей."
        ),
    },
    {
        "author_email": "elena.lang@mentorproof.demo",
        "category": "Иностранные языки",
        "skill": "Английский язык",
        "title": "Как преодолеть языковой барьер за 15 минут практики в день",
        "content": (
            "Частая проблема на уровне B1–B2: человек хорошо читает документацию, но "
            "зависает в живом диалоге. Делюсь техникой shadowing и форматом коротких "
            "созвонов с взаимным фидбеком без страха ошибиться в грамматике."
        ),
    },
    {
        "author_email": "elena.lang@mentorproof.demo",
        "category": "Иностранные языки",
        "skill": "Технический английский",
        "title": "Полезные фразы для System Design и Code Review на английском",
        "content": (
            "Собрала шпаргалку выражений для мягкого и конструктивного код-ревью: "
            "как предложить рефакторинг (Have you considered...), уточнить краевые случаи "
            "и аргументировать выбор архитектуры на созвоне с командой."
        ),
    },
    {
        "author_email": "dmitry.design@mentorproof.demo",
        "category": "Дизайн",
        "skill": "Figma",
        "title": "Как структурировать токены и Variables в дизайн-системе Figma",
        "content": (
            "Переводим проект на светлую и тёмную тему через Figma Variables. "
            "Обсуждаем двухуровневую схему: базовые палитры (primitives) и семантические "
            "токены (bg-primary, text-muted). Как вы называете токены для состояний hover?"
        ),
    },
    {
        "author_email": "dmitry.design@mentorproof.demo",
        "category": "Дизайн",
        "skill": "UI/UX дизайн",
        "title": "Типичные ошибки первого экрана и онбординга в веб-сервисах",
        "content": (
            "Разобрал 10 учебных проектов: чаще всего перегружают первый экран формой "
            "из 8 полей или прячут основное действие под тремя кликами. Готов провести "
            "взаимный разбор макетов — присылайте ссылки или описывайте сценарий."
        ),
    },
    {
        "author_email": "ivan.data@mentorproof.demo",
        "category": "Аналитика данных",
        "skill": "Машинное обучение",
        "title": "Как бороться с переобучением на табличных данных малого объёма",
        "content": (
            "Есть датасет на 1200 строк с 40 признаками. Градиентный бустинг сразу даёт "
            "0.98 на трейне и 0.71 на кросс-валидации. Какие техники регуляризации и "
            "отбора признаков лучше работают в вашей практике?"
        ),
    },
    {
        "author_email": "olga.frontend@mentorproof.demo",
        "category": "Программирование",
        "skill": "JavaScript",
        "title": "Управление состоянием в React без лишнего бойлерплейта",
        "content": (
            "Когда в небольшом SPA достаточно Context + useReducer, а с какого момента "
            "стоит переходить на Zustand или TanStack Query для серверного кэша?"
        ),
    },
    {
        "author_email": "sergey.devops@mentorproof.demo",
        "category": "Программирование",
        "skill": "Docker",
        "title": "Уменьшение размера Docker-образа для Python и Node.js через multi-stage build",
        "content": (
            "Образ фронтенда и бэкенда сейчас весит почти гигабайт и долго катится в CI. "
            "Какие приёмы с multi-stage build, slim-базами и кэшированием слоёв лучше всего "
            "помогают сжать образ без потери скорости сборки?"
        ),
    },
    {
        "author_email": "ivan.data@mentorproof.demo",
        "category": "Аналитика данных",
        "skill": "A/B тестирование",
        "title": "Как выбрать метрику для A/B-теста при высокой дисперсии выручки?",
        "content": (
            "Средний чек на пользователя сильно перекошен выбросами, из-за чего MDE выходит "
            "слишком большим. Стоит ли переходить на CUPED, бутстрап или квантили?"
        ),
    },
    {
        "author_email": "alex.python@mentorproof.demo",
        "category": "Программирование",
        "skill": "SQL",
        "title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "content": (
            "На проекте таблица заказов выросла до 50+ млн строк. Нужно добавить индекс, "
            "ограничение NOT NULL и удалить пару устаревших колонок через Alembic без простоя. "
            "Как вы выстраиваете порядок шагов, чтобы не поймать AccessExclusiveLock?"
        ),
    },
    {
        "author_email": "elena.lang@mentorproof.demo",
        "category": "Иностранные языки",
        "skill": "Английский язык",
        "title": "Частые ошибки в артиклях и временах на технических созвонах",
        "content": (
            "Многие разработчики на созвонах путают Present Perfect и Past Simple, когда "
            "рассказывают о своём опыте, и теряют артикли перед терминами. Какая практика "
            "помогает быстрее довести это до автоматизма?"
        ),
    },
    {
        "author_email": "dmitry.design@mentorproof.demo",
        "category": "Дизайн",
        "skill": "Дизайн-системы",
        "title": "Передача дизайн-системы в разработку: от Figma Variables к CSS-переменным",
        "content": (
            "Как организовать единое именование токенов отступов, радиусов и цветов, "
            "чтобы дизайнер и фронтендер разговаривали на одном языке."
        ),
    },
]

SEED_COMMENTS: list[dict[str, str | None]] = [
    {
        "key": "py_1",
        "post_title": "Как правильно обрабатывать ошибки в asyncio.TaskGroup и asyncio.gather?",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Для независимых внешних запросов я чаще оставляю gather(return_exceptions=True), "
            "чтобы один таймаут не ронял весь батч. А TaskGroup отлично подходит для связанных "
            "задач, где без одной остальной результат не имеет смысла."
        ),
    },
    {
        "key": "py_2",
        "post_title": "Как правильно обрабатывать ошибки в asyncio.TaskGroup и asyncio.gather?",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": "py_1",
        "content": (
            "Согласен! И ещё с TaskGroup очень удобно использовать синтаксис except* "
            "для раздельной обработки сетевых ошибок и ошибок валидации."
        ),
    },
    {
        "key": "sql_1",
        "post_title": "Оптимизация медленного JOIN по таблице событий в PostgreSQL",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Если в WHERE есть равенство по category_id и диапазон/сортировка по created_at, "
            "составной индекс (category_id, created_at DESC) обычно решает проблему. "
            "Покажите вывод EXPLAIN ANALYZE, если есть под рукой."
        ),
    },
    {
        "key": "sql_2",
        "post_title": "Оптимизация медленного JOIN по таблице событий в PostgreSQL",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": "sql_1",
        "content": (
            "Спасибо! После добавления составного индекса и сужения выборки до JOIN "
            "время выполнения упало с 2.4 секунды до 18 мс."
        ),
    },
    {
        "key": "math_1",
        "post_title": "Геометрический смысл собственных значений и SVD-разложения",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Очень наглядная аналогия с эллипсом! В ML на этом держится PCA: "
            "сингулярные значения показывают дисперсию вдоль главных компонент."
        ),
    },
    {
        "key": "math_2",
        "post_title": "Геометрический смысл собственных значений и SVD-разложения",
        "author_email": "maria.math@mentorproof.demo",
        "parent_key": "math_1",
        "content": (
            "Да, именно так. Если матрица ковариаций симметрична, её собственные векторы "
            "ортогональны, и SVD по сути совпадает со спектральным разложением."
        ),
    },
    {
        "key": "eng_1",
        "post_title": "Полезные фразы для System Design и Code Review на английском",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Очень выручает формулировка 'Nit: ...' для мелких стилевых замечаний, "
            "чтобы автор PR понимал, что это не блокер."
        ),
    },
    {
        "key": "eng_2",
        "post_title": "Полезные фразы для System Design и Code Review на английском",
        "author_email": "dmitry.design@mentorproof.demo",
        "parent_key": None,
        "content": (
            "А в дизайн-ревью отлично работает 'What if we try...' — снимает защитную "
            "реакцию и переводит обсуждение в совместный поиск решения."
        ),
    },
    {
        "key": "eng_3",
        "post_title": "Полезные фразы для System Design и Code Review на английском",
        "author_email": "elena.lang@mentorproof.demo",
        "parent_key": "eng_1",
        "content": (
            "Отличное дополнение! 'Nit:' и 'Non-blocking:' — мастхэв в любом "
            "международном репозитории."
        ),
    },
    {
        "key": "ml_1",
        "post_title": "Как бороться с переобучением на табличных данных малого объёма",
        "author_email": "maria.math@mentorproof.demo",
        "parent_key": None,
        "content": (
            "На 1200 строках часто лучше начать с логистической регрессии с L1/L2 "
            "регуляризацией или сильно ограничить глубину деревьев (max_depth=3, "
            "min_child_samples=30) и использовать StratifiedKFold."
        ),
    },
    {
        "key": "ml_2",
        "post_title": "Как бороться с переобучением на табличных данных малого объёма",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": "ml_1",
        "content": (
            "Попробовал Ridge + отбор топ-12 фичей по permutation importance: "
            "разрыв между трейном и валидацией сократился почти до нуля (0.81 vs 0.79)."
        ),
    },
    {
        "key": "js_1",
        "post_title": "Управление состоянием в React без лишнего бойлерплейта",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Для запросов к API лучше сразу вынести всё в TanStack Query, а в Context "
            "оставить только тему, авторизацию и UI-настройки."
        ),
    },
    {
        "key": "docker_1",
        "post_title": "Уменьшение размера Docker-образа для Python и Node.js через multi-stage build",
        "author_email": "olga.frontend@mentorproof.demo",
        "parent_key": None,
        "content": (
            "У нас после перехода на multi-stage и .dockerignore образ фронтенда "
            "уменьшился с 950 МБ до 45 МБ."
        ),
    },
    {
        "key": "docker_2",
        "post_title": "Уменьшение размера Docker-образа для Python и Node.js через multi-stage build",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": "docker_1",
        "content": (
            "А для Python ещё сильно ускоряет сборку кэш pip/uv и разделение "
            "зависимостей от копирования исходников app/."
        ),
    },
    {
        "key": "ab_1",
        "post_title": "Как выбрать метрику для A/B-теста при высокой дисперсии выручки?",
        "author_email": "maria.math@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Если выбросы единичные, винзоризация по 99-му перцентилю плюс CUPED "
            "обычно снижают дисперсию на 25–40%."
        ),
    },
    {
        "key": "ab_2",
        "post_title": "Как выбрать метрику для A/B-теста при высокой дисперсии выручки?",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": "ab_1",
        "content": (
            "У нас ещё хорошо работала разбивка на конверсию в покупку и средний чек "
            "среди платящих пользователей."
        ),
    },
    {
        "key": "pg_mig_1",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Начни с lock_timeout = '2s' перед ALTER TABLE: лучше миграция упадёт "
            "с повтором, чем поставит очередь запросов в ожидание AccessExclusiveLock."
        ),
    },
    {
        "key": "pg_mig_2",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "sergey.devops@mentorproof.demo",
        "parent_key": "pg_mig_1",
        "content": ("Плюсую! Плюс мы добавили проверку unsafe-миграций прямо в CI-пайплайн."),
    },
    {
        "key": "pg_mig_3",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": "pg_mig_2",
        "content": ("А чем проверяете в CI — squawk или самописным скриптом поверх SQL?"),
    },
    {
        "key": "pg_mig_4",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "sergey.devops@mentorproof.demo",
        "parent_key": "pg_mig_3",
        "content": (
            "Используем squawk на PR плюс отдельный pre-deploy check, который "
            "отлавливает CREATE INDEX без CONCURRENTLY."
        ),
    },
    {
        "key": "pg_mig_5",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "olga.frontend@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Как фронтендеру мне всегда важно понимать, как вы переживаете удаление "
            "колонки: ведь старые клиенты ещё какое-то время могут слать старый контракт."
        ),
    },
    {
        "key": "pg_mig_6",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": "pg_mig_5",
        "content": (
            "Используем паттерн expand-and-contract: сначала перестаём читать/писать "
            "колонку в коде и убираем NOT NULL, и только в следующем релизе делаем DROP."
        ),
    },
    {
        "key": "pg_mig_7",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "sergey.devops@mentorproof.demo",
        "parent_key": "pg_mig_6",
        "content": (
            "А для нового NOT NULL удобно добавить CHECK (col IS NOT NULL) NOT VALID, "
            "затем прогнать VALIDATE CONSTRAINT без блокировки чтения и записи."
        ),
    },
    {
        "key": "pg_mig_8",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": None,
        "content": (
            "А если перед NOT NULL нужно заполнить старые строки на 50+ млн записей — "
            "делать backfill батчами по primary key?"
        ),
    },
    {
        "key": "pg_mig_9",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "ivan.data@mentorproof.demo",
        "parent_key": "pg_mig_8",
        "content": (
            "Да, именно батчами по 5–10 тысяч строк по id с короткой паузой и контролем "
            "lag реплики, чтобы не забить I/O и autovacuum."
        ),
    },
    {
        "key": "pg_mig_10",
        "post_title": "Как проводить миграции в PostgreSQL без блокировки продакшен-таблиц?",
        "author_email": "dmitry.design@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Очень полезные ответы! Утащил себе схему про expand-and-contract — "
            "теперь проще согласовывать доработки API с бэкендом."
        ),
    },
    {
        "key": "lang_err_1",
        "post_title": "Частые ошибки в артиклях и временах на технических созвонах",
        "author_email": "alex.python@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Очень полезная тема! После разбора Present Perfect стало намного проще "
            "описывать свой опыт и результаты релизов."
        ),
    },
    {
        "key": "design_1",
        "post_title": "Передача дизайн-системы в разработку: от Figma Variables к CSS-переменным",
        "author_email": "olga.frontend@mentorproof.demo",
        "parent_key": None,
        "content": (
            "Когда имена токенов в Figma совпадают с CSS custom properties 1-в-1, "
            "ревью вёрстки занимает в два раза меньше времени."
        ),
    },
]

SEED_REACTIONS: list[tuple[str, str]] = [
    ("py_1", "alex.python@mentorproof.demo"),
    ("py_1", "sergey.devops@mentorproof.demo"),
    ("py_1", "olga.frontend@mentorproof.demo"),
    ("py_2", "ivan.data@mentorproof.demo"),
    ("py_2", "olga.frontend@mentorproof.demo"),
    ("sql_1", "ivan.data@mentorproof.demo"),
    ("sql_1", "maria.math@mentorproof.demo"),
    ("sql_1", "sergey.devops@mentorproof.demo"),
    ("sql_1", "dmitry.design@mentorproof.demo"),
    ("sql_2", "alex.python@mentorproof.demo"),
    ("math_1", "maria.math@mentorproof.demo"),
    ("math_1", "alex.python@mentorproof.demo"),
    ("eng_1", "elena.lang@mentorproof.demo"),
    ("eng_1", "dmitry.design@mentorproof.demo"),
    ("eng_1", "ivan.data@mentorproof.demo"),
    ("eng_2", "elena.lang@mentorproof.demo"),
    ("eng_3", "alex.python@mentorproof.demo"),
    ("eng_3", "dmitry.design@mentorproof.demo"),
    ("ml_1", "ivan.data@mentorproof.demo"),
    ("ml_1", "alex.python@mentorproof.demo"),
    ("js_1", "olga.frontend@mentorproof.demo"),
    ("js_1", "dmitry.design@mentorproof.demo"),
    ("docker_1", "sergey.devops@mentorproof.demo"),
    ("docker_2", "sergey.devops@mentorproof.demo"),
    ("docker_2", "olga.frontend@mentorproof.demo"),
    ("ab_1", "ivan.data@mentorproof.demo"),
    ("ab_1", "alex.python@mentorproof.demo"),
    ("ab_2", "ivan.data@mentorproof.demo"),
    ("ab_2", "maria.math@mentorproof.demo"),
    ("pg_mig_1", "alex.python@mentorproof.demo"),
    ("pg_mig_1", "sergey.devops@mentorproof.demo"),
    ("pg_mig_2", "alex.python@mentorproof.demo"),
    ("pg_mig_4", "alex.python@mentorproof.demo"),
    ("pg_mig_4", "ivan.data@mentorproof.demo"),
    ("pg_mig_4", "olga.frontend@mentorproof.demo"),
    ("pg_mig_5", "alex.python@mentorproof.demo"),
    ("pg_mig_5", "dmitry.design@mentorproof.demo"),
    ("pg_mig_6", "olga.frontend@mentorproof.demo"),
    ("pg_mig_6", "ivan.data@mentorproof.demo"),
    ("pg_mig_6", "maria.math@mentorproof.demo"),
    ("pg_mig_6", "dmitry.design@mentorproof.demo"),
    ("pg_mig_7", "alex.python@mentorproof.demo"),
    ("pg_mig_7", "sergey.devops@mentorproof.demo"),
    ("pg_mig_7", "maria.math@mentorproof.demo"),
    ("pg_mig_9", "maria.math@mentorproof.demo"),
    ("pg_mig_9", "alex.python@mentorproof.demo"),
    ("pg_mig_9", "sergey.devops@mentorproof.demo"),
    ("pg_mig_10", "alex.python@mentorproof.demo"),
    ("pg_mig_10", "olga.frontend@mentorproof.demo"),
    ("lang_err_1", "elena.lang@mentorproof.demo"),
    ("lang_err_1", "ivan.data@mentorproof.demo"),
    ("design_1", "dmitry.design@mentorproof.demo"),
    ("design_1", "alex.python@mentorproof.demo"),
]
SEED_CONVERSATIONS = [
    {
        "user1": "alex.python@mentorproof.demo",
        "user2": "ivan.data@mentorproof.demo",
        "topic": "Оптимизация PostgreSQL",
    },
    {
        "user1": "maria.math@mentorproof.demo",
        "user2": "ivan.data@mentorproof.demo",
        "topic": "Линейная алгебра и SVD",
    },
    {
        "user1": "elena.lang@mentorproof.demo",
        "user2": "alex.python@mentorproof.demo",
        "topic": "Техническое собеседование на английском",
    },
    {
        "user1": "dmitry.design@mentorproof.demo",
        "user2": "alex.python@mentorproof.demo",
        "topic": "UI/UX и дизайн интерфейса",
    },
    {
        "user1": "elena.lang@mentorproof.demo",
        "user2": "maria.math@mentorproof.demo",
        "topic": "Подготовка к выступлению на английском",
    },
    {
        "user1": "sergey.devops@mentorproof.demo",
        "user2": "alex.python@mentorproof.demo",
        "topic": "Основы SQL-запросов",
    },
]


class SeedMessage(TypedDict):
    sender: str
    content: str


class SeedConversationMessages(TypedDict):
    topic: str
    messages: list[SeedMessage]


SEED_MESSAGES: list[SeedConversationMessages] = [
    {
        "topic": "Оптимизация PostgreSQL",
        "messages": [
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Привет, Алексей! Делаю ленту событий для сервиса и хочу на одном занятии "
                    "разобрать архитектуру REST API и курсорную пагинацию. Возьмёшь меня?"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Привет, Иван! Конечно, давай созвонимся или разберём код прямо здесь. "
                    "Отправляй заявку на занятие по Веб-разработке."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": ("Заявку отправил и согласовали на 18:00. Я на месте, готов начинать!"),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Начинаем занятие «Проектирование REST API и курсорной пагинации»! "
                    "Скидывай, как у тебя сейчас устроен запрос выборки и пагинации."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Сейчас у меня обычный OFFSET/LIMIT по created_at DESC, но уже на 50-й "
                    "странице запрос выполняется 420 мс, и при добавлении новых записей "
                    "дублируются элементы между страницами."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Да, классическая проблема OFFSET: база всё равно сканирует и отбрасывает "
                    "предыдущие строки, а сдвиг ленты ломает окна. Переходи на keyset-пагинацию: "
                    "передавай в cursor пару (created_at, id) и фильтруй через "
                    "WHERE (created_at, id) < (:ts, :id)."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Понял! А почему в курсоре важно добавлять именно id к created_at, а не "
                    "ограничиться одной датой? И как лучше отдавать has_next без COUNT(*)?"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Если две записи созданы в одну миллисекунду, одна дата потеряет строки — "
                    "id гарантирует строгий порядок. Плюс создай составной индекс "
                    "(created_at DESC, id DESC), а для has_next запрашивай limit + 1 строк: "
                    "если пришло больше limit, значит есть следующая страница."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Переписал запрос и добавил составной индекс — время ответа упало с 420 мс "
                    "до 6 мс, а дубликаты исчезли! Спасибо, на сегодня всё разобрали."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Отличный результат! Нажимаю «Завершить занятие», чтобы практика "
                    "зафиксировалась в профиле."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Занятие завершено, оставил тебе отзыв по Веб-разработке! Кстати, хочу "
                    "продолжить на следующей неделе уже по FastAPI — обсудим структуру проекта?"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Рад помочь! Давай конечно — расскажи, что именно хочешь вынести в разбор "
                    "на следующем занятии."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Собираю новый сервис: хочу разобраться, как чисто разделять роутеры, "
                    "сервисный слой и репозитории, как прокидывать AsyncSession через Depends "
                    "и сделать единый обработчик ошибок API."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Супер, отличная программа на 45 минут. Если четверг в 19:00 подходит — "
                    "отправляй заявку на новое занятие по Python, я подтвержу."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Отправил заявку по теме «Разработка REST API на FastAPI»! Когда "
                    "подтвердишь и нажмём «Начать занятие», сразу разберём мои роутеры."
                ),
            },
        ],
    },
    {
        "topic": "Линейная алгебра и SVD",
        "messages": [
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Мария, здравствуйте! Хочу разобраться с SVD-разложением и автоматизацией "
                    "матричных вычислений на Python."
                ),
            },
            {
                "sender": "maria.math@mentorproof.demo",
                "content": (
                    "Здравствуйте, Иван! Отличная задача. Разберём пример на матрице 2×2 "
                    "и перенесём вычисления в NumPy."
                ),
            },
            {
                "sender": "ivan.data@mentorproof.demo",
                "content": (
                    "Отправил запрос на занятие «Автоматизация математических вычислений». "
                    "Подойдёт созвониться в среду в 19:00?"
                ),
            },
            {
                "sender": "maria.math@mentorproof.demo",
                "content": (
                    "Да, занятие подтвердила! В среду в 19:00 всё подробно разберём на практике."
                ),
            },
        ],
    },
    {
        "topic": "Техническое собеседование на английском",
        "messages": [
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Елена, добрый день! Мне нужна практика английского перед техническим "
                    "интервью на позицию Python-разработчика."
                ),
            },
            {
                "sender": "elena.lang@mentorproof.demo",
                "content": (
                    "Добрый день, Алексей! Можем провести пробное интервью: 30 минут "
                    "вопросов и 15 минут разбора формулировок."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Отличный формат, давайте в среду в 18:30. Отправил вам запрос на занятие "
                    "по английскому."
                ),
            },
            {
                "sender": "elena.lang@mentorproof.demo",
                "content": (
                    "Занятие подтвердила! Вот ссылка на комнату созвона: "
                    "https://meet.jit.si/repka-english-interview — жду вас в 18:30."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": "Спасибо за ссылку, уже подключаюсь!",
            },
            {
                "sender": "elena.lang@mentorproof.demo",
                "content": (
                    "Занятие прошло отлично — вы уверенно отвечали на технические вопросы! "
                    "Если оставите пару слов в отзыве, буду рада."
                ),
            },
        ],
    },
    {
        "topic": "UI/UX и дизайн интерфейса",
        "messages": [
            {
                "sender": "dmitry.design@mentorproof.demo",
                "content": (
                    "Привет, Алексей! Хочу освоить основы Python для автоматизации рутины "
                    "в дизайн-системе. Поможешь разобраться на одном занятии?"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Привет, Дмитрий! Конечно, посмотрим твою задачу и напишем первый скрипт. "
                    "Отправляй запрос на занятие по Python."
                ),
            },
            {
                "sender": "dmitry.design@mentorproof.demo",
                "content": (
                    "Спасибо за занятие по Python! Скрипт уже работает и экономит время, "
                    "оставил отзыв в профиле."
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Рад был помочь! Если понадобится спроектировать базу данных под твой "
                    "пет-проект — пиши, проведём второе занятие."
                ),
            },
            {
                "sender": "dmitry.design@mentorproof.demo",
                "content": (
                    "Как раз собрал структуру экранов и нужно разложить сущности по таблицам. "
                    "Позанимаемся по SQL и индексам — отправил запрос!"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Отлично поработали над схемой БД и индексами! Спасибо за ещё один отзыв "
                    "после занятия."
                ),
            },
        ],
    },
    {
        "topic": "Основы SQL-запросов",
        "messages": [
            {
                "sender": "sergey.devops@mentorproof.demo",
                "content": (
                    "Привет, Алексей! Хочу подтянуть базовые SQL-запросы и JOIN для разбора "
                    "логов в PostgreSQL. Поможешь?"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": (
                    "Привет, Сергей! Конечно, отправляй запрос на занятие — как раз сейчас "
                    "свободен, можем сразу начать."
                ),
            },
            {
                "sender": "sergey.devops@mentorproof.demo",
                "content": (
                    "Отправил запрос по теме «Основы SQL-запросов» и подключил тестовую таблицу!"
                ),
            },
            {
                "sender": "alex.python@mentorproof.demo",
                "content": ("Подтвердил и запустил занятие, переходим к первым SELECT и JOIN."),
            },
        ],
    },
]

SEED_INVITATIONS = [
    {
        "sender": "alex.python@mentorproof.demo",
        "recipient": "maria.math@mentorproof.demo",
        "status": "pending",
    },
    {
        "sender": "olga.frontend@mentorproof.demo",
        "recipient": "alex.python@mentorproof.demo",
        "status": "pending",
    },
    {
        "sender": "dmitry.design@mentorproof.demo",
        "recipient": "ivan.data@mentorproof.demo",
        "status": "pending",
    },
    {
        "sender": "elena.lang@mentorproof.demo",
        "recipient": "maria.math@mentorproof.demo",
        "status": "accepted",
    },
    {
        "sender": "ivan.data@mentorproof.demo",
        "recipient": "elena.lang@mentorproof.demo",
        "status": "rejected",
    },
    {
        "sender": "maria.math@mentorproof.demo",
        "recipient": "dmitry.design@mentorproof.demo",
        "status": "cancelled",
    },
]

SEED_SESSIONS = [
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "ivan.data@mentorproof.demo",
        "skill": "Python",
        "topic": "Разработка REST API на FastAPI",
        "status": "proposed",
    },
    {
        "mentor": "maria.math@mentorproof.demo",
        "student": "ivan.data@mentorproof.demo",
        "skill": "Python",
        "topic": "Автоматизация математических вычислений",
        "status": "agreed",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "sergey.devops@mentorproof.demo",
        "skill": "SQL",
        "topic": "Основы SQL-запросов",
        "status": "in_progress",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "dmitry.design@mentorproof.demo",
        "skill": "Python",
        "topic": "Основы Python для автоматизации",
        "status": "completed",
    },
    {
        "mentor": "ivan.data@mentorproof.demo",
        "student": "olga.frontend@mentorproof.demo",
        "skill": "SQL",
        "topic": "Оптимизация запросов PostgreSQL",
        "status": "completed",
    },
    {
        "mentor": "maria.math@mentorproof.demo",
        "student": "dmitry.design@mentorproof.demo",
        "skill": "Python",
        "topic": "Практика анализа данных",
        "status": "under_review",
    },
    {
        "mentor": "elena.lang@mentorproof.demo",
        "student": "ivan.data@mentorproof.demo",
        "skill": "Python",
        "topic": "Введение в программирование",
        "status": "cancelled",
    },
    {
        "mentor": "maria.math@mentorproof.demo",
        "student": "olga.frontend@mentorproof.demo",
        "skill": "Линейная алгебра",
        "topic": "Матрицы и преобразования для 3D-графики",
        "status": "completed",
    },
    {
        "mentor": "dmitry.design@mentorproof.demo",
        "student": "sergey.devops@mentorproof.demo",
        "skill": "Figma",
        "topic": "Ревью прототипа админ-панели",
        "status": "completed",
    },
    {
        "mentor": "elena.lang@mentorproof.demo",
        "student": "alex.python@mentorproof.demo",
        "skill": "Английский язык",
        "topic": "Практика английского перед техническим интервью",
        "status": "completed",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "sergey.devops@mentorproof.demo",
        "skill": "Python",
        "topic": "Асинхронный CLI и автоматизация деплоя на Python",
        "status": "completed",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "olga.frontend@mentorproof.demo",
        "skill": "Python",
        "topic": "Автоматизация разбора учебных текстов на Python",
        "status": "completed",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "dmitry.design@mentorproof.demo",
        "skill": "SQL",
        "topic": "Проектирование схемы базы данных и индексов",
        "status": "completed",
    },
    {
        "mentor": "alex.python@mentorproof.demo",
        "student": "ivan.data@mentorproof.demo",
        "skill": "Веб-разработка",
        "topic": "Проектирование REST API и курсорной пагинации",
        "status": "completed",
    },
    {
        "mentor": "ivan.data@mentorproof.demo",
        "student": "elena.lang@mentorproof.demo",
        "skill": "SQL",
        "topic": "Аналитические запросы и оконные функции в SQL",
        "status": "completed",
    },
    {
        "mentor": "ivan.data@mentorproof.demo",
        "student": "sergey.devops@mentorproof.demo",
        "skill": "Машинное обучение",
        "topic": "Валидация моделей и борьба с переобучением",
        "status": "completed",
    },
    {
        "mentor": "ivan.data@mentorproof.demo",
        "student": "olga.frontend@mentorproof.demo",
        "skill": "A/B тестирование",
        "topic": "Расчёт выборки и оценка результатов A/B-теста",
        "status": "completed",
    },
]


class SeedReview(TypedDict):
    session_topic: str
    comment: str
    status: str
    scores: dict[str, int]


SEED_REVIEWS: list[SeedReview] = [
    {
        "session_topic": "Основы Python для автоматизации",
        "comment": "Отличное занятие! Наставник подробно объяснил основы Python и помог разобраться с практическими задачами.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Оптимизация запросов PostgreSQL",
        "comment": "Разобрали EXPLAIN ANALYZE, индексы и способы ускорения SQL-запросов. Очень полезно!",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 4,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Матрицы и преобразования для 3D-графики",
        "comment": "Отличная подача, наконец-то понял матрицы поворота и ортогональные базисы.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 4,
        },
    },
    {
        "session_topic": "Ревью прототипа админ-панели",
        "comment": "Дали много конкретных советов по сетке, контрастности и навигации.",
        "status": "published",
        "scores": {
            "knowledge": 4,
            "communication": 5,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Асинхронный CLI и автоматизация деплоя на Python",
        "comment": (
            "Разобрали asyncio и аккуратную обработку ошибок при деплое, "
            "сразу перенесли в рабочий скрипт."
        ),
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Автоматизация разбора учебных текстов на Python",
        "comment": "Очень понятно и без лишней теории, помог написать парсер с нуля.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 4,
        },
    },
    {
        "session_topic": "Проектирование схемы базы данных и индексов",
        "comment": "Помог нормализовать таблицы и подобрать составные индексы под запросы.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 4,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Проектирование REST API и курсорной пагинации",
        "comment": "Отличный разбор контрактов API, статусов ошибок и курсорной пагинации.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Аналитические запросы и оконные функции в SQL",
        "comment": "На реальных примерах показал ROW_NUMBER, LAG и расчёт когорт.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 5,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Валидация моделей и борьба с переобучением",
        "comment": "Разобрали StratifiedKFold и отбор признаков — качество на валидации выросло.",
        "status": "published",
        "scores": {
            "knowledge": 5,
            "communication": 4,
            "effectiveness": 5,
        },
    },
    {
        "session_topic": "Расчёт выборки и оценка результатов A/B-теста",
        "comment": "Чётко объяснил расчёт MDE и проверку статистической значимости.",
        "status": "published",
        "scores": {
            "knowledge": 4,
            "communication": 5,
            "effectiveness": 5,
        },
    },
]


async def seed_reviews(
    session: AsyncSession,
    users_map: dict[str, User],
    sessions_map: dict[str, Session],
) -> None:
    """Создать отзывы студентов и оценки по трём критериям без дубликатов."""
    from app.models.review import Review
    from app.models.review_score import ReviewScore

    created_reviews = 0
    created_scores = 0
    expected_criteria = {"knowledge", "communication", "effectiveness"}

    for item in SEED_REVIEWS:
        learning_session = sessions_map[item["session_topic"]]

        if learning_session.status != "completed":
            raise ValueError(
                f"Нельзя публиковать отзыв для сессии со статусом {learning_session.status}"
            )

        if set(item["scores"]) != expected_criteria:
            raise ValueError("Для отзыва обязательны все три критерия")

        for value in item["scores"].values():
            if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 5:
                raise ValueError("Оценка должна быть целым числом от 1 до 5")

        reviewer = next(
            user for user in users_map.values() if user.id == learning_session.student_id
        )
        reviewee = next(
            user for user in users_map.values() if user.id == learning_session.mentor_id
        )

        if reviewer.id == reviewee.id:
            raise ValueError("Нельзя создать отзыв самому себе")

        stmt = select(Review).where(Review.session_id == learning_session.id)
        result = await session.execute(stmt)
        review = result.scalar_one_or_none()

        if review is None:
            review = Review(
                session_id=learning_session.id,
                reviewer_id=reviewer.id,
                reviewee_id=reviewee.id,
                comment=item["comment"],
                status=item["status"],
            )
            session.add(review)
            await session.flush()
            created_reviews += 1
            print(f"Отзыв создан: {item['session_topic']}")
        else:
            if review.reviewer_id != reviewer.id or review.reviewee_id != reviewee.id:
                raise ValueError("У существующего отзыва неверные участники")
            print(f"Отзыв уже существует: {item['session_topic']}")

        for criterion_code, value in item["scores"].items():
            score_stmt = select(ReviewScore).where(
                ReviewScore.review_id == review.id,
                ReviewScore.criterion_code == criterion_code,
            )
            score_result = await session.execute(score_stmt)
            existing_score = score_result.scalar_one_or_none()

            if existing_score is not None:
                continue

            session.add(
                ReviewScore(
                    review_id=review.id,
                    criterion_code=criterion_code,
                    value=value,
                )
            )
            await session.flush()
            created_scores += 1

    print("-" * 50)
    print(f"Отзывы готовы. Создано отзывов: {created_reviews}, оценок: {created_scores}.")


async def seed_categories_and_skills(
    session: AsyncSession,
) -> tuple[dict[str, Category], dict[str, SkillTag]]:
    """Заполнить базу категорий и навыков, если они еще не созданы."""
    from app.models.category import Category
    from app.models.skill_tag import SkillTag

    created_categories_count = 0
    created_skills_count = 0
    categories_map: dict[str, Category] = {}
    skills_map: dict[str, SkillTag] = {}

    for cat_name, cat_data in SEED_DATA.items():
        # Проверяем наличие категории
        stmt_cat = select(Category).where(Category.name == cat_name)
        result_cat = await session.execute(stmt_cat)
        category = result_cat.scalar_one_or_none()

        if category is None:
            category = Category(
                name=cat_name,
                description=cat_data["description"],
            )
            session.add(category)
            await session.flush()  # Получаем category.id
            created_categories_count += 1
            print(f"Категория добавлена: {cat_name}")
        else:
            print(f"Категория уже существует: {cat_name}")

        categories_map[cat_name] = category

        for skill_name, skill_desc in cat_data["skills"]:
            # Проверяем наличие навыка
            stmt_skill = select(SkillTag).where(SkillTag.name == skill_name)
            result_skill = await session.execute(stmt_skill)
            skill = result_skill.scalar_one_or_none()

            if skill is None and skill_name == "Английский язык":
                legacy_stmt = select(SkillTag).where(SkillTag.name == "Английский (разговорный)")
                skill = (await session.execute(legacy_stmt)).scalar_one_or_none()
                if skill is not None:
                    skill.name = skill_name
                    skill.description = skill_desc
                    await session.flush()
                    print("  ~ Навык переименован: Английский (разговорный) -> Английский язык")

            if skill is None:
                skill = SkillTag(
                    category_id=category.id,
                    name=skill_name,
                    description=skill_desc,
                    status="active",
                )
                session.add(skill)
                await session.flush()
                created_skills_count += 1
                print(f"  + Навык добавлен: {skill_name}")
            else:
                print(f"  ~ Навык уже существует: {skill_name}")

            skills_map[skill_name] = skill

    print("-" * 50)
    print(
        f"Справочники готовы. Создано категорий: {created_categories_count}, "
        f"создано навыков: {created_skills_count}."
    )
    return categories_map, skills_map


async def seed_users(session: AsyncSession) -> dict[str, User]:
    """Заполнить базу тестовыми пользователями и их профилями."""
    from app.core.security import hash_password
    from app.models.profile import Profile
    from app.models.user import User

    created_users_count = 0
    users_map: dict[str, User] = {}

    for user_data in SEED_USERS:
        stmt = select(User).where(User.email == user_data["email"])
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                role=user_data["role"],
                status="active",
            )
            session.add(user)
            await session.flush()

            profile = Profile(
                user_id=user.id,
                display_name=user_data["display_name"],
                avatar_url=user_data.get("avatar_url"),
                bio=user_data["bio"],
                location=user_data["location"],
            )
            session.add(profile)
            await session.flush()
            created_users_count += 1
            print(f"Пользователь добавлен: {user_data['email']}")
        else:
            stmt_profile = select(Profile).where(Profile.user_id == user.id)
            profile_res = await session.execute(stmt_profile)
            existing_profile = profile_res.scalar_one_or_none()
            if existing_profile is None:
                session.add(
                    Profile(
                        user_id=user.id,
                        display_name=user_data["display_name"],
                        avatar_url=user_data.get("avatar_url"),
                        bio=user_data["bio"],
                        location=user_data["location"],
                    )
                )
                await session.flush()
            elif existing_profile.avatar_url is None and user_data.get("avatar_url"):
                existing_profile.avatar_url = user_data["avatar_url"]
                await session.flush()
            print(f"Пользователь уже существует: {user_data['email']}")

        users_map[user_data["email"]] = user

    print("-" * 50)
    print(f"Пользователи готовы. Создано пользователей: {created_users_count}.")
    return users_map


async def seed_posts(
    session: AsyncSession,
    users_map: dict[str, User],
    categories_map: dict[str, Category],
    skills_map: dict[str, SkillTag],
) -> dict[str, HubPost]:
    """Заполнить базу демонстрационными публикациями в хабах."""
    from app.models.hub_post import HubPost

    created_posts_count = 0
    posts_map: dict[str, HubPost] = {}

    for post_data in SEED_POSTS:
        author = users_map[post_data["author_email"]]
        category = categories_map[post_data["category"]]
        skill = skills_map.get(post_data["skill"])

        stmt = select(HubPost).where(
            HubPost.author_id == author.id,
            HubPost.title == post_data["title"],
        )
        result = await session.execute(stmt)
        post = result.scalar_one_or_none()

        if post is None:
            post = HubPost(
                author_id=author.id,
                category_id=category.id,
                skill_id=skill.id if skill is not None else None,
                title=post_data["title"],
                content=post_data["content"],
                status="published",
            )
            session.add(post)
            await session.flush()
            created_posts_count += 1
            print(f"Публикация добавлена: {post_data['title']}")
        else:
            print(f"Публикация уже существует: {post_data['title']}")

        posts_map[post_data["title"]] = post

    print("-" * 50)
    print(f"Публикации готовы. Создано публикаций: {created_posts_count}.")
    return posts_map


async def seed_comments(
    session: AsyncSession,
    posts_map: dict[str, HubPost],
    users_map: dict[str, User],
) -> dict[str, Comment]:
    """Заполнить базу стартовыми комментариями и вложенными ответами."""
    from app.models.comment import Comment

    created_comments_count = 0
    comments_by_key: dict[str, Comment] = {}

    for item in SEED_COMMENTS:
        key = item["key"]
        post_title = item["post_title"]
        author_email = item["author_email"]
        content = item["content"]
        parent_key = item["parent_key"]

        if key is None or post_title is None or author_email is None or content is None:
            continue

        post = posts_map[post_title]
        author = users_map[author_email]
        parent_comment = comments_by_key[parent_key] if parent_key is not None else None

        stmt = select(Comment).where(
            Comment.post_id == post.id,
            Comment.author_id == author.id,
            Comment.content == content,
        )
        result = await session.execute(stmt)
        comment = result.scalar_one_or_none()

        if comment is None:
            comment = Comment(
                post_id=post.id,
                author_id=author.id,
                parent_id=parent_comment.id if parent_comment is not None else None,
                content=content,
                status="published",
            )
            session.add(comment)
            await session.flush()
            created_comments_count += 1
            print(f"  + Комментарий добавлен ({key}) к посту: {post_title[:40]}...")
        else:
            print(f"  ~ Комментарий уже существует ({key})")

        comments_by_key[key] = comment

    print("-" * 50)
    print(f"Комментарии готовы. Создано комментариев: {created_comments_count}.")
    return comments_by_key


async def seed_conversations(
    session: AsyncSession,
    users_map: dict[str, User],
) -> dict[str, Conversation]:
    """Создать демонстрационные личные диалоги без дубликатов."""
    from sqlalchemy import and_, or_

    from app.models.conversation import Conversation

    conversations_map: dict[str, Conversation] = {}
    created_count = 0

    for item in SEED_CONVERSATIONS:
        user1 = users_map[item["user1"]]
        user2 = users_map[item["user2"]]

        if user1.id == user2.id:
            raise ValueError("Нельзя создать диалог пользователя с самим собой")

        stmt = select(Conversation).where(
            or_(
                and_(
                    Conversation.user1_id == user1.id,
                    Conversation.user2_id == user2.id,
                ),
                and_(
                    Conversation.user1_id == user2.id,
                    Conversation.user2_id == user1.id,
                ),
            )
        )

        result = await session.execute(stmt)
        conversation = result.scalar_one_or_none()

        if conversation is None:
            conversation = Conversation(
                user1_id=user1.id,
                user2_id=user2.id,
            )
            session.add(conversation)
            await session.flush()
            created_count += 1
            print(f"Диалог создан: {item['topic']}")
        else:
            print(f"Диалог уже существует: {item['topic']}")

        conversations_map[item["topic"]] = conversation

    print("-" * 50)
    print(f"Диалоги готовы. Создано: {created_count}.")
    return conversations_map


async def seed_messages(
    session: AsyncSession,
    users_map: dict[str, User],
    conversations_map: dict[str, Conversation],
) -> None:
    """Добавить историю сообщений в демонстрационные диалоги."""
    from app.models.message import Message

    created_count = 0
    now = datetime.now(UTC)

    for item in SEED_MESSAGES:
        conversation = conversations_map[item["topic"]]
        messages_list = item["messages"]

        for idx, message_data in enumerate(messages_list):
            sender_email = message_data["sender"]
            sender = users_map[sender_email]
            content = message_data["content"]
            is_already_read = any(
                later["sender"] != sender_email for later in messages_list[idx + 1 :]
            )

            stmt = select(Message).where(
                Message.conversation_id == conversation.id,
                Message.sender_id == sender.id,
                Message.content == content,
            )
            result = await session.execute(stmt)
            existing_message = result.scalar_one_or_none()

            if existing_message is not None:
                if is_already_read and existing_message.read_at is None:
                    existing_message.read_at = now
                continue

            message = Message(
                conversation_id=conversation.id,
                sender_id=sender.id,
                content=content,
                read_at=now if is_already_read else None,
            )
            session.add(message)
            await session.flush()
            created_count += 1

    print("-" * 50)
    print(f"Личные сообщения готовы. Создано: {created_count}.")


async def seed_invitations(
    session: AsyncSession,
    users_map: dict[str, User],
) -> None:
    """Добавить демонстрационные приглашения в личные диалоги."""
    from sqlalchemy import and_, or_

    from app.models.conversation import Conversation
    from app.models.invitation import ConversationInvitation

    created_count = 0

    for item in SEED_INVITATIONS:
        sender = users_map[item["sender"]]
        recipient = users_map[item["recipient"]]

        conv_stmt = select(Conversation.id).where(
            or_(
                and_(
                    Conversation.user1_id == sender.id,
                    Conversation.user2_id == recipient.id,
                ),
                and_(
                    Conversation.user1_id == recipient.id,
                    Conversation.user2_id == sender.id,
                ),
            )
        )
        if item["status"] == "pending" and (await session.execute(conv_stmt)).scalar_one_or_none():
            print(f"Диалог уже существует, pending-приглашение пропущено: {item['sender']}")
            continue

        stmt = select(ConversationInvitation).where(
            or_(
                and_(
                    ConversationInvitation.sender_id == sender.id,
                    ConversationInvitation.recipient_id == recipient.id,
                ),
                and_(
                    ConversationInvitation.sender_id == recipient.id,
                    ConversationInvitation.recipient_id == sender.id,
                ),
            )
        )
        result = await session.execute(stmt)
        existing = result.scalars().first()

        if existing is not None:
            print(f"Приглашение между участниками уже существует ({existing.status})")
            continue

        invitation = ConversationInvitation(
            sender_id=sender.id,
            recipient_id=recipient.id,
            status=item["status"],
        )
        session.add(invitation)
        await session.flush()
        created_count += 1
        print(f"Приглашение создано: {item['status']}")

    print("-" * 50)
    print(f"Приглашения готовы. Создано: {created_count}.")


async def seed_sessions(
    session: AsyncSession,
    users_map: dict[str, User],
    skills_map: dict[str, SkillTag],
) -> dict[str, Session]:
    """Создать демонстрационные учебные сессии без дубликатов."""
    from app.models.session import Session
    from app.repositories.conversation_repository import conversation_repository

    created_count = 0
    sessions_map: dict[str, Session] = {}

    for item in SEED_SESSIONS:
        mentor = users_map[item["mentor"]]
        student = users_map[item["student"]]
        skill = skills_map[item["skill"]]

        if mentor.id == student.id:
            raise ValueError("Наставник и студент должны быть разными")

        stmt = select(Session).where(
            Session.mentor_id == mentor.id,
            Session.student_id == student.id,
            Session.skill_tag_id == skill.id,
            Session.topic == item["topic"],
        )
        result = await session.execute(stmt)
        existing = result.scalars().first()

        if existing is not None:
            sessions_map[item["topic"]] = existing
            print(f"Сессия уже существует: {item['topic']}")
            continue

        conversation = await conversation_repository.get_or_create_conversation(
            mentor.id,
            student.id,
            session,
        )

        status = item["status"]
        started_at = None
        ended_at = None
        completed_by_id = None
        dispute_reason = None
        disputed_at = None

        if status in ("in_progress", "completed", "under_review"):
            started_at = datetime.now(UTC) - timedelta(days=7)

        if status in ("completed", "under_review"):
            if started_at is None:
                raise ValueError("Для завершённой сессии необходима дата начала")
            ended_at = started_at + timedelta(hours=1)
            completed_by_id = mentor.id

        if status == "under_review":
            assert ended_at is not None
            dispute_reason = "Проверка корректности проведения занятия"
            disputed_at = ended_at + timedelta(hours=2)

        new_session = Session(
            mentor_id=mentor.id,
            student_id=student.id,
            skill_tag_id=skill.id,
            conversation_id=conversation.id,
            topic=item["topic"],
            status=status,
            started_at=started_at,
            ended_at=ended_at,
            completed_by_id=completed_by_id,
            dispute_reason=dispute_reason,
            disputed_at=disputed_at,
        )

        session.add(new_session)
        await session.flush()

        sessions_map[item["topic"]] = new_session
        created_count += 1
        print(f"Сессия создана: {item['topic']} ({status})")

    print("-" * 50)
    print(f"Учебные сессии готовы. Создано: {created_count}.")
    return sessions_map


async def seed_reactions(
    session: AsyncSession,
    comments_by_key: dict[str, Comment],
    users_map: dict[str, User],
) -> None:
    """Поставить демонстрационные реакции на комментарии без дубликатов."""
    from app.repositories.reaction_repository import reaction_repository

    created_reactions = 0
    for comment_key, reactor_email in SEED_REACTIONS:
        comment = comments_by_key.get(comment_key)
        reactor = users_map.get(reactor_email)
        if comment is None or reactor is None or comment.author_id == reactor.id:
            continue
        _, created = await reaction_repository.add_or_get(reactor.id, comment.id, session=session)
        if created:
            created_reactions += 1

    print("-" * 50)
    print(f"Реакции готовы. Создано реакций: {created_reactions}.")


async def seed_all(session: AsyncSession) -> None:
    """Полностью наполнить базу начальными данными и зафиксировать транзакцию."""
    categories_map, skills_map = await seed_categories_and_skills(session)
    users_map = await seed_users(session)
    posts_map = await seed_posts(session, users_map, categories_map, skills_map)
    comments_by_key = await seed_comments(session, posts_map, users_map)
    await seed_reactions(session, comments_by_key, users_map)
    conversations_map = await seed_conversations(session, users_map)
    await seed_messages(session, users_map, conversations_map)
    await seed_invitations(session, users_map)
    sessions_map = await seed_sessions(session, users_map, skills_map)
    await seed_reviews(session, users_map, sessions_map)
    await session.commit()
    print("Инициализация всех начальных данных завершена успешно.")


async def seed_reputation_metrics() -> None:
    """Начислить Karma и пересчитать показатели демонстрационных пользователей."""
    from app.core.config import settings
    from app.core.database import AsyncSessionLocal
    from app.models.comment import Comment
    from app.models.hub_post import HubPost
    from app.models.skill_tag import SkillTag
    from app.models.user import User
    from app.repositories.metric_repository import metric_repository

    async with AsyncSessionLocal() as session:
        # Karma за демонстрационные публикации.
        for item in SEED_POSTS:
            stmt = (
                select(HubPost.id, User.id)
                .join(User, User.id == HubPost.author_id)
                .where(
                    User.email == item["author_email"],
                    HubPost.title == item["title"],
                )
            )
            row = (await session.execute(stmt)).one_or_none()
            if row is None:
                raise ValueError(f"Не найдена публикация: {item['title']}")

            post_id, author_id = row
            await metric_repository.record_karma_event(
                user_id=author_id,
                event_type="POST_CREATED",
                points=settings.KARMA_POST_CREATED,
                source_type="post",
                source_id=post_id,
                idempotency_key=f"post:{post_id}",
                session=session,
            )

        # Karma за демонстрационные комментарии.
        for comment_item in SEED_COMMENTS:
            if not all(
                comment_item.get(key) is not None
                for key in ("post_title", "author_email", "content")
            ):
                continue

            comment_stmt = (
                select(Comment.id, User.id, HubPost.author_id)
                .join(User, User.id == Comment.author_id)
                .join(HubPost, HubPost.id == Comment.post_id)
                .where(
                    User.email == comment_item["author_email"],
                    HubPost.title == comment_item["post_title"],
                    Comment.content == comment_item["content"],
                )
            )
            comment_row = (await session.execute(comment_stmt)).one_or_none()
            if comment_row is None:
                raise ValueError(f"Не найден комментарий: {comment_item['key']}")

            comment_id, author_id, post_author_id = comment_row
            if author_id == post_author_id:
                continue
            await metric_repository.record_karma_event(
                user_id=author_id,
                event_type="COMMENT_CREATED",
                points=settings.KARMA_COMMENT_CREATED,
                source_type="comment",
                source_id=comment_id,
                idempotency_key=f"comment:{comment_id}",
                session=session,
            )

        # Karma за демонстрационные реакции на комментарии.
        comment_lookup: dict[str, tuple[UUID, UUID]] = {}
        for comment_item in SEED_COMMENTS:
            key = comment_item.get("key")
            if not key or not comment_item.get("post_title") or not comment_item.get("content"):
                continue
            c_stmt = (
                select(Comment.id, Comment.author_id)
                .join(HubPost, HubPost.id == Comment.post_id)
                .where(
                    HubPost.title == comment_item["post_title"],
                    Comment.content == comment_item["content"],
                )
            )
            c_row = (await session.execute(c_stmt)).one_or_none()
            if c_row is not None:
                comment_lookup[key] = (c_row[0], c_row[1])

        for comment_key, reactor_email in SEED_REACTIONS:
            comment_info = comment_lookup.get(comment_key)
            reactor_id = await session.scalar(select(User.id).where(User.email == reactor_email))
            if comment_info is None or reactor_id is None:
                continue
            comment_id, author_id = comment_info
            if author_id == reactor_id:
                continue
            await metric_repository.record_karma_event(
                user_id=author_id,
                event_type="COMMENT_REACTION_RECEIVED",
                points=settings.KARMA_COMMENT_REACTION_RECEIVED,
                source_type="comment",
                source_id=comment_id,
                idempotency_key=f"reaction:{reactor_id}:{comment_id}",
                session=session,
            )

        # Hard Skills и Soft Skills для демонстрационных наставников.
        mentor_ids = set()
        mentor_skill_pairs = set()

        for item in SEED_SESSIONS:
            stmt = (
                select(User.id, SkillTag.id)
                .select_from(User)
                .join(SkillTag, SkillTag.name == item["skill"])
                .where(User.email == item["mentor"])
            )
            row = (await session.execute(stmt)).one_or_none()
            if row is None:
                raise ValueError(f"Не найден наставник или навык: {item['topic']}")

            mentor_id, skill_id = row
            mentor_ids.add(mentor_id)
            mentor_skill_pairs.add((mentor_id, skill_id))

        for mentor_id, skill_id in mentor_skill_pairs:
            await metric_repository.recalculate_hard_skill(mentor_id, skill_id, session=session)

        for mentor_id in mentor_ids:
            await metric_repository.recalculate_soft_skill(mentor_id, session=session)

        await session.commit()

    print("Показатели Hard Skills, Soft Skills и Karma обновлены.")


async def main() -> None:
    backend_dir = Path(__file__).resolve().parent.parent
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    from app.core.config import settings
    from app.core.database import AsyncSessionLocal

    if settings.APP_ENV not in ("dev", "test"):
        raise RuntimeError("Скрипт seed_data.py предназначен только для окружений dev и test.")

    print("Начало наполнения базы данных начальными данными (Seed Data)...")
    async with AsyncSessionLocal() as session:
        await seed_all(session)

    await seed_reputation_metrics()


if __name__ == "__main__":
    asyncio.run(main())
