"""prevent duplicate pending invitations

Revision ID: 6d0ae85c5ffc
Revises: 3669ee33ebb3
"""

from collections.abc import Sequence

from alembic import op

revision: str = "6d0ae85c5ffc"
down_revision: str | Sequence[str] | None = "3669ee33ebb3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE UNIQUE INDEX uq_pending_invitation_user_pair
        ON conversation_invitations (
            LEAST(sender_id, recipient_id),
            GREATEST(sender_id, recipient_id)
        )
        WHERE status = 'pending'
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX uq_pending_invitation_user_pair")
