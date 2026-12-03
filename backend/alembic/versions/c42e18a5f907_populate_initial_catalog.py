"""Заполнить справочник категорий и навыков.

Revision ID: c42e18a5f907
Revises: b7e2f4a1c309
"""

from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from alembic import op
from app.core.initial_catalog import INITIAL_CATALOG

revision = "c42e18a5f907"
down_revision = "b7e2f4a1c309"
branch_labels = None
depends_on = None

categories = sa.table(
    "categories",
    sa.column("id", sa.UUID()),
    sa.column("name", sa.String()),
    sa.column("description", sa.Text()),
)
skills = sa.table(
    "skill_tags",
    sa.column("id", sa.UUID()),
    sa.column("category_id", sa.UUID()),
    sa.column("name", sa.String()),
    sa.column("description", sa.Text()),
)


def upgrade() -> None:
    for category_name, data in INITIAL_CATALOG.items():
        matching_categories = sa.select(categories.c.id).where(categories.c.name == category_name)
        op.execute(
            categories.insert().from_select(
                ["id", "name", "description"],
                sa.select(
                    sa.literal(uuid4(), type_=sa.UUID()),
                    sa.literal(category_name),
                    sa.literal(data["description"]),
                ).where(~matching_categories.exists()),
            )
        )

        category_id = matching_categories.order_by(categories.c.id).limit(1).scalar_subquery()
        for skill_name, description in data["skills"]:
            if skill_name == "Английский язык":
                existing_skill = sa.select(skills.c.id).where(skills.c.name == skill_name)
                op.execute(
                    skills.update()
                    .where(skills.c.name == "Английский (разговорный)", ~existing_skill.exists())
                    .values(name=skill_name, description=description)
                )
            op.execute(
                insert(skills)
                .values(id=uuid4(), category_id=category_id, name=skill_name, description=description)
                .on_conflict_do_nothing(index_elements=[skills.c.name])
            )


def downgrade() -> None:
    # Записи справочника могут использоваться публикациями и встречами.
    pass
