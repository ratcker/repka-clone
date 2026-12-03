"""Application entry point."""

import logging
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.auth import router as auth_router
from app.api.categories import router as categories_router
from app.api.comments import router as comments_router
from app.api.conversations import router as conversations_router
from app.api.health import router as health_router
from app.api.metrics import router as metrics_router
from app.api.posts import router as posts_router
from app.api.profile import router as profile_router
from app.api.reviews import router as reviews_router
from app.api.sessions import router as sessions_router
from app.core.config import settings
from app.core.database import engine
from app.core.errors import AppError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения: очистка соединений с БД при остановке."""
    yield
    await engine.dispose()


docs_prefix = "/api" if settings.APP_ENV == "prod" else ""
app = FastAPI(
    title="MentorProof API",
    lifespan=lifespan,
    docs_url=f"{docs_prefix}/docs",
    redoc_url=f"{docs_prefix}/redoc",
    openapi_url=f"{docs_prefix}/openapi.json",
    swagger_ui_oauth2_redirect_url=f"{docs_prefix}/docs/oauth2-redirect",
)

# Настройка CORS для разрешения кросс-доменных запросов с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list,
    request_id: str | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "requestId": request_id or uuid4().hex[:8],
            }
        },
    )


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return _error_response(
        exc.status_code,
        exc.code,
        exc.message,
        exc.details,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(str(part) for part in err["loc"][1:]),
            "code": err["type"],
            "message": err["msg"],
        }
        for err in exc.errors()
    ]
    return _error_response(
        400,
        "VALIDATION_ERROR",
        "Некорректные данные запроса",
        details,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code_map = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
    }
    code = code_map.get(exc.status_code, "HTTP_ERROR")
    message = exc.detail if isinstance(exc.detail, str) else "Ошибка HTTP-запроса"
    return _error_response(exc.status_code, code, message, [])


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = uuid4().hex[:8]
    logger.exception(
        "Unhandled exception requestId=%s method=%s path=%s",
        request_id,
        request.method,
        request.url.path,
    )
    return _error_response(
        500,
        "INTERNAL_SERVER_ERROR",
        "Внутренняя ошибка сервера",
        [],
        request_id=request_id,
    )


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(categories_router)
app.include_router(conversations_router)
app.include_router(posts_router)
app.include_router(comments_router)
app.include_router(metrics_router)
app.include_router(sessions_router)
app.include_router(reviews_router)
