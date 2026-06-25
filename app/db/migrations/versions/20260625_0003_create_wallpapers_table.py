"""create wallpapers table

Revision ID: 20260625_0003
Revises: 20260625_0002
Create Date: 2026-06-25 00:03:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "20260625_0003"
down_revision: Union[str, None] = "20260625_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "wallpapers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("pair_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("last_updated_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("s3_bucket", sa.Text(), nullable=False),
        sa.Column("s3_key", sa.Text(), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("thumbnail_s3_key", sa.Text(), nullable=True),
        sa.Column("thumbnail_url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('active', 'deleted')",
            name="wallpapers_status_check",
        ),
        sa.CheckConstraint("version >= 1", name="wallpapers_version_positive_check"),
        sa.ForeignKeyConstraint(
            ["pair_id"],
            ["pairs.id"],
            name="fk_wallpapers_pair_id_pairs",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name="fk_wallpapers_created_by_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["last_updated_by"],
            ["users.id"],
            name="fk_wallpapers_last_updated_by_users",
            ondelete="RESTRICT",
        ),
    )
    op.create_index("wallpapers_pair_id_idx", "wallpapers", ["pair_id"])
    op.create_index("wallpapers_pair_status_idx", "wallpapers", ["pair_id", "status"])
    op.create_index("wallpapers_status_idx", "wallpapers", ["status"])

    op.add_column(
        "pairs",
        sa.Column("active_wallpaper_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_pairs_active_wallpaper_id_wallpapers",
        "pairs",
        "wallpapers",
        ["active_wallpaper_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_pairs_active_wallpaper_id_wallpapers", "pairs", type_="foreignkey")
    op.drop_column("pairs", "active_wallpaper_id")

    op.drop_index("wallpapers_status_idx", table_name="wallpapers")
    op.drop_index("wallpapers_pair_status_idx", table_name="wallpapers")
    op.drop_index("wallpapers_pair_id_idx", table_name="wallpapers")
    op.drop_table("wallpapers")
