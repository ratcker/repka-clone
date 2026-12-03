"""Health check endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.errors import AppError

router = APIRouter(tags=["health"])


@router.get("/health")
@router.get("/api/v1/health")
def health():
    """Liveness-проверка API."""
    return {"status": "ok"}


@router.get("/health/ready")
@router.get("/api/v1/health/ready")
async def readiness(db: AsyncSession = Depends(get_db)):
    """Readiness-проверка доступности PostgreSQL."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as err:
        raise AppError(503, "SERVICE_UNAVAILABLE", "База данных недоступна") from err
    return {"status": "ok", "database": "ok"}
