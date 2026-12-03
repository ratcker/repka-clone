"""PostgreSQL repository for private conversations, invitations and messages."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import and_, func, or_, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.conversation import Conversation
from app.models.invitation import ConversationInvitation
from app.models.message import Message
from app.models.user import User


class PostgresConversationRepository:
    """Репозиторий приватных диалогов на базе PostgreSQL."""

    async def get_active_user(
        self,
        user_id: UUID,
        session: AsyncSession,
    ) -> User | None:
        result = await session.execute(
            select(User)
            .options(selectinload(User.profile))
            .where(
                User.id == user_id,
                User.status == "active",
            )
        )
        return result.scalar_one_or_none()

    async def get_existing_conversation(
        self,
        first_user_id: UUID,
        second_user_id: UUID,
        session: AsyncSession,
    ) -> Conversation | None:
        user1_id, user2_id = sorted((first_user_id, second_user_id))
        result = await session.execute(
            select(Conversation).where(
                func.least(Conversation.user1_id, Conversation.user2_id) == user1_id,
                func.greatest(Conversation.user1_id, Conversation.user2_id) == user2_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_pending_invitation(
        self,
        first_user_id: UUID,
        second_user_id: UUID,
        session: AsyncSession,
    ) -> ConversationInvitation | None:
        result = await session.execute(
            select(ConversationInvitation).where(
                ConversationInvitation.status == "pending",
                or_(
                    and_(
                        ConversationInvitation.sender_id == first_user_id,
                        ConversationInvitation.recipient_id == second_user_id,
                    ),
                    and_(
                        ConversationInvitation.sender_id == second_user_id,
                        ConversationInvitation.recipient_id == first_user_id,
                    ),
                ),
            )
        )
        return result.scalar_one_or_none()

    async def create_invitation(
        self,
        sender_id: UUID,
        recipient_id: UUID,
        session: AsyncSession,
    ) -> ConversationInvitation:
        invitation = ConversationInvitation(
            id=uuid4(),
            sender_id=sender_id,
            recipient_id=recipient_id,
            status="pending",
        )
        session.add(invitation)
        await session.flush()
        return invitation

    async def get_invitation(
        self,
        invitation_id: UUID,
        session: AsyncSession,
    ) -> ConversationInvitation | None:
        result = await session.execute(
            select(ConversationInvitation).where(ConversationInvitation.id == invitation_id)
        )
        return result.scalar_one_or_none()

    async def list_invitations(
        self,
        user_id: UUID,
        direction: str,
        session: AsyncSession,
    ) -> list[ConversationInvitation]:
        condition = (
            ConversationInvitation.recipient_id == user_id
            if direction == "incoming"
            else ConversationInvitation.sender_id == user_id
        )

        result = await session.execute(
            select(ConversationInvitation)
            .where(condition)
            .order_by(ConversationInvitation.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_invitation_status(
        self,
        invitation: ConversationInvitation,
        status: str,
        session: AsyncSession,
    ) -> ConversationInvitation:
        invitation.status = status
        invitation.updated_at = datetime.now(UTC)
        await session.flush()
        return invitation

    async def get_or_create_conversation(
        self,
        first_user_id: UUID,
        second_user_id: UUID,
        session: AsyncSession,
    ) -> Conversation:
        user1_id, user2_id = sorted((first_user_id, second_user_id))

        statement = (
            pg_insert(Conversation)
            .values(
                id=uuid4(),
                user1_id=user1_id,
                user2_id=user2_id,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    func.least(Conversation.user1_id, Conversation.user2_id),
                    func.greatest(Conversation.user1_id, Conversation.user2_id),
                ]
            )
        )

        await session.execute(statement)

        result = await session.execute(
            select(Conversation).where(
                func.least(Conversation.user1_id, Conversation.user2_id) == user1_id,
                func.greatest(Conversation.user1_id, Conversation.user2_id) == user2_id,
            )
        )
        return result.scalar_one()

    async def get_conversation(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> Conversation | None:
        result = await session.execute(
            select(Conversation)
            .options(
                selectinload(Conversation.user1).selectinload(User.profile),
                selectinload(Conversation.user2).selectinload(User.profile),
            )
            .where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()

    async def list_conversations(
        self,
        user_id: UUID,
        session: AsyncSession,
    ) -> list[Conversation]:
        result = await session.execute(
            select(Conversation)
            .options(
                selectinload(Conversation.user1).selectinload(User.profile),
                selectinload(Conversation.user2).selectinload(User.profile),
            )
            .where(
                or_(
                    Conversation.user1_id == user_id,
                    Conversation.user2_id == user_id,
                )
            )
            .order_by(Conversation.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_conversation_summaries(
        self,
        conversation_ids: list[UUID],
        user_id: UUID,
        session: AsyncSession,
    ) -> tuple[dict[UUID, Message], dict[UUID, int]]:
        """Get last messages and unread counts for multiple conversations."""

        if not conversation_ids:
            return {}, {}

        ranked_messages = (
            select(
                Message.id,
                Message.conversation_id,
                func.row_number()
                .over(
                    partition_by=Message.conversation_id,
                    order_by=(Message.created_at.desc(), Message.id.desc()),
                )
                .label("row_num"),
            )
            .where(Message.conversation_id.in_(conversation_ids))
            .subquery()
        )

        last_messages_result = await session.execute(
            select(Message)
            .join(ranked_messages, Message.id == ranked_messages.c.id)
            .where(ranked_messages.c.row_num == 1)
        )

        last_messages = {
            message.conversation_id: message for message in last_messages_result.scalars().all()
        }

        unread_result = await session.execute(
            select(Message.conversation_id, func.count(Message.id))
            .where(
                Message.conversation_id.in_(conversation_ids),
                Message.sender_id != user_id,
                Message.read_at.is_(None),
            )
            .group_by(Message.conversation_id)
        )

        unread_counts = {conversation_id: count for conversation_id, count in unread_result.all()}

        return last_messages, unread_counts

    async def get_last_message(
        self,
        conversation_id: UUID,
        session: AsyncSession,
    ) -> Message | None:
        result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create_message(
        self,
        conversation_id: UUID,
        sender_id: UUID,
        text: str,
        session: AsyncSession,
    ) -> Message:
        message = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            sender_id=sender_id,
            content=text,
        )
        session.add(message)
        await session.flush()
        return message

    async def list_messages(
        self,
        conversation_id: UUID,
        limit: int,
        cursor: UUID | None,
        session: AsyncSession,
    ) -> list[Message] | None:
        statement = select(Message).where(Message.conversation_id == conversation_id)

        if cursor is not None:
            cursor_result = await session.execute(
                select(Message.created_at, Message.id).where(
                    Message.id == cursor,
                    Message.conversation_id == conversation_id,
                )
            )
            cursor_data = cursor_result.one_or_none()

            if cursor_data is None:
                return None

            statement = statement.where(
                tuple_(Message.created_at, Message.id)
                < tuple_(cursor_data.created_at, cursor_data.id)
            )

        statement = statement.order_by(Message.created_at.desc(), Message.id.desc()).limit(
            limit + 1
        )

        result = await session.execute(statement)
        return list(result.scalars().all())

    async def count_unread(
        self,
        conversation_id: UUID,
        user_id: UUID,
        session: AsyncSession,
    ) -> int:
        result = await session.execute(
            select(func.count(Message.id)).where(
                Message.conversation_id == conversation_id,
                Message.sender_id != user_id,
                Message.read_at.is_(None),
            )
        )
        return result.scalar_one()

    async def mark_messages_read(
        self,
        conversation_id: UUID,
        user_id: UUID,
        session: AsyncSession,
    ) -> None:
        await session.execute(
            update(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.sender_id != user_id,
                Message.read_at.is_(None),
            )
            .values(read_at=datetime.now(UTC))
        )
        await session.flush()


conversation_repository = PostgresConversationRepository()
