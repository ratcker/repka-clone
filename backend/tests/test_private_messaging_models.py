from sqlalchemy import CheckConstraint, ForeignKeyConstraint

from app.models import Conversation, ConversationInvitation, Message


def test_private_messaging_tables():
    assert Conversation.__tablename__ == "conversations"
    assert ConversationInvitation.__tablename__ == "conversation_invitations"
    assert Message.__tablename__ == "messages"


def test_conversation_columns():
    columns = set(Conversation.__table__.columns.keys())
    assert columns == {"id", "user1_id", "user2_id", "created_at"}


def test_invitation_columns():
    columns = set(ConversationInvitation.__table__.columns.keys())
    assert columns == {
        "id",
        "sender_id",
        "recipient_id",
        "status",
        "created_at",
        "updated_at",
    }


def test_message_columns():
    columns = set(Message.__table__.columns.keys())
    assert columns == {
        "id",
        "conversation_id",
        "sender_id",
        "content",
        "read_at",
        "created_at",
    }


def test_conversation_unique_pair_index():
    indexes = Conversation.__table__.indexes
    assert any(index.name == "uq_conversations_user_pair" and index.unique for index in indexes)


def test_private_messaging_checks():
    expected = {
        Conversation: {"ck_conversations_different_users"},
        ConversationInvitation: {
            "ck_invitation_different_users",
            "ck_invitation_status",
        },
        Message: {"ck_messages_content_not_blank"},
    }

    for model, required_names in expected.items():
        existing = {
            constraint.name
            for constraint in model.__table__.constraints
            if isinstance(constraint, CheckConstraint)
        }
        assert required_names <= existing


def test_private_messaging_foreign_keys():
    expected = {
        Conversation: 2,
        ConversationInvitation: 2,
        Message: 2,
    }

    for model, count in expected.items():
        foreign_keys = [
            constraint
            for constraint in model.__table__.constraints
            if isinstance(constraint, ForeignKeyConstraint)
        ]
        assert len(foreign_keys) == count
