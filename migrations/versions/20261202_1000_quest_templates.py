"""quest templates: CRUD owned by one account

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-02

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "quest_templates",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("notes", sa.String(2000), nullable=True),
        sa.Column("xp_reward", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("xp_reward BETWEEN 1 AND 200", name="ck_quest_templates_xp_reward"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    # One index for the only list query: newest first, tie-broken by id so the
    # order is stable when two rows share a timestamp.
    op.execute(
        "CREATE INDEX ix_quest_templates_user_created "
        "ON quest_templates (user_id, created_at DESC, id DESC)"
    )


def downgrade() -> None:
    op.drop_index("ix_quest_templates_user_created", table_name="quest_templates")
    op.drop_table("quest_templates")
