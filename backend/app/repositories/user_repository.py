"""PostgreSQL user repository implementation."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.profile import Profile
from app.models.revoked_token import RevokedToken
from app.models.user import User


@dataclass
class UserRecord:
    id: UUID
    email: str
    password_hash: str
    display_name: str
    role: str
    status: str
    created_at: datetime
    updated_at: datetime | None = None
    avatar_url: str | None = None
    bio: str | None = None
    location: str | None = None


class PostgresUserRepository:
    """Репозиторий пользователей и профилей на базе PostgreSQL и SQLAlchemy."""

    @staticmethod
    def _to_record(user: User) -> UserRecord:
        profile = user.profile
        return UserRecord(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            display_name=profile.display_name if profile else "",
            role=user.role,
            status=user.status,
            created_at=user.created_at,
            updated_at=profile.updated_at if profile and profile.updated_at else user.updated_at,
            avatar_url=profile.avatar_url if profile else None,
            bio=profile.bio if profile else None,
            location=profile.location if profile else None,
        )

    async def get_by_email(self, email: str, session: AsyncSession) -> UserRecord | None:
        stmt = (
            select(User)
            .options(selectinload(User.profile))
            .where(func.lower(User.email) == email.lower())
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            return None
        return self._to_record(user)

    async def get_by_id(self, user_id: UUID, session: AsyncSession) -> UserRecord | None:
        stmt = select(User).options(selectinload(User.profile)).where(User.id == user_id)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            return None
        return self._to_record(user)

    async def get_by_ids(
        self, user_ids: Collection[UUID], session: AsyncSession
    ) -> dict[UUID, UserRecord]:
        if not user_ids:
            return {}
        stmt = select(User).options(selectinload(User.profile)).where(User.id.in_(user_ids))
        users = await session.scalars(stmt)
        return {user.id: self._to_record(user) for user in users}

    async def create(
        self,
        email: str,
        password_hash: str,
        display_name: str,
        session: AsyncSession,
    ) -> UserRecord:
        user_id = uuid4()
        user = User(
            id=user_id,
            email=email.lower(),
            password_hash=password_hash,
            role="user",
            status="active",
        )
        profile = Profile(
            id=uuid4(),
            user_id=user_id,
            display_name=display_name,
        )
        session.add(user)
        session.add(profile)
        await session.flush()
        await session.refresh(user, attribute_names=["profile"])
        return self._to_record(user)

    async def update_profile(
        self,
        user_id: UUID,
        updates: dict[str, str | None],
        session: AsyncSession,
    ) -> UserRecord | None:
        stmt = select(User).options(selectinload(User.profile)).where(User.id == user_id)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            return None

        if user.profile is None:
            user.profile = Profile(
                id=uuid4(),
                user_id=user.id,
                display_name="",
            )
            session.add(user.profile)

        field_mapping = {
            "displayName": "display_name",
            "avatarUrl": "avatar_url",
            "bio": "bio",
            "location": "location",
        }

        for field, value in updates.items():
            if field in field_mapping:
                setattr(user.profile, field_mapping[field], value)

        now = datetime.now(UTC)
        user.profile.updated_at = now
        user.updated_at = now

        await session.flush()
        await session.refresh(user, attribute_names=["profile"])
        return self._to_record(user)

    async def revoke_token(
        self,
        jti: str,
        expires_at: datetime,
        session: AsyncSession,
    ) -> bool:
        """Атомарно помечает refresh-токен отозванным; возвращает False, если он уже отозван."""
        now = datetime.now(UTC)
        await session.execute(delete(RevokedToken).where(RevokedToken.expires_at <= now))
        stmt = (
            pg_insert(RevokedToken)
            .values(jti=jti, expires_at=expires_at)
            .on_conflict_do_nothing(index_elements=[RevokedToken.jti])
            .returning(RevokedToken.jti)
        )
        return (await session.scalar(stmt)) is not None


user_repository = PostgresUserRepository()
