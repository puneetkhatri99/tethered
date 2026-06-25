"""create pairs table

Revision ID: 20260625_0002
Revises: 20260623_0001
Create Date: 2026-06-25 00:02:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "20260625_0002"
down_revision: Union[str, None] = "20260623_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pairs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_a_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_b_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_a_code", sa.String(length=8), nullable=False),
        sa.Column("user_b_code", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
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
        sa.CheckConstraint("user_a_id <> user_b_id", name="pairs_users_not_same_check"),
        sa.CheckConstraint(
            "status IN ('active', 'removed', 'blocked')",
            name="pairs_status_check",
        ),
        sa.ForeignKeyConstraint(
            ["user_a_id"],
            ["users.id"],
            name="fk_pairs_user_a_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_b_id"],
            ["users.id"],
            name="fk_pairs_user_b_id_users",
            ondelete="RESTRICT",
        ),
    )
    op.create_index("pairs_user_a_id_idx", "pairs", ["user_a_id"])
    op.create_index("pairs_user_b_id_idx", "pairs", ["user_b_id"])
    op.create_index("pairs_status_idx", "pairs", ["status"])


def downgrade() -> None:
    op.drop_index("pairs_status_idx", table_name="pairs")
    op.drop_index("pairs_user_b_id_idx", table_name="pairs")
    op.drop_index("pairs_user_a_id_idx", table_name="pairs")
    op.drop_table("pairs")
