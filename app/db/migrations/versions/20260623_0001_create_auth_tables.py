"""create auth tables

Revision ID: 20260623_0001
Revises: None
Create Date: 2026-06-23 00:01:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "20260623_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("email_verified", sa.Boolean(), nullable=False),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active_partnership_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("pairing_token", sa.String(length=8), nullable=False),
        sa.Column("paired", sa.Boolean(), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False),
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
        sa.CheckConstraint(
            "status IN ('active', 'disabled', 'deleted')",
            name="users_status_check",
        ),
        sa.UniqueConstraint("pairing_token", name="uq_users_pairing_token"),
    )

    op.create_index(
        "users_email_unique_idx",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )
    op.create_index("users_active_partnership_id_idx", "users", ["active_partnership_id"])

    op.create_table(
        "email_verification_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_email_verification_tokens_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("token_hash", name="uq_email_verification_tokens_token_hash"),
    )
    op.create_index(
        "email_verification_tokens_user_id_idx",
        "email_verification_tokens",
        ["user_id"],
    )
    op.create_index(
        "email_verification_tokens_token_hash_idx",
        "email_verification_tokens",
        ["token_hash"],
    )

    op.create_table(
        "refresh_token_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("refresh_token_hash", sa.Text(), nullable=False),
        sa.Column("device_id", sa.Text(), nullable=True),
        sa.Column("device_name", sa.Text(), nullable=True),
        sa.Column("platform", sa.Text(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_refresh_token_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("refresh_token_hash", name="uq_refresh_token_sessions_refresh_token_hash"),
    )
    op.create_index("refresh_token_sessions_user_id_idx", "refresh_token_sessions", ["user_id"])
    op.create_index(
        "refresh_token_sessions_refresh_token_hash_idx",
        "refresh_token_sessions",
        ["refresh_token_hash"],
    )
    op.create_index("refresh_token_sessions_expires_at_idx", "refresh_token_sessions", ["expires_at"])

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_password_reset_tokens_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_token_hash"),
    )
    op.create_index("password_reset_tokens_user_id_idx", "password_reset_tokens", ["user_id"])
    op.create_index("password_reset_tokens_token_hash_idx", "password_reset_tokens", ["token_hash"])


def downgrade() -> None:
    op.drop_index("password_reset_tokens_token_hash_idx", table_name="password_reset_tokens")
    op.drop_index("password_reset_tokens_user_id_idx", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")

    op.drop_index("refresh_token_sessions_expires_at_idx", table_name="refresh_token_sessions")
    op.drop_index("refresh_token_sessions_refresh_token_hash_idx", table_name="refresh_token_sessions")
    op.drop_index("refresh_token_sessions_user_id_idx", table_name="refresh_token_sessions")
    op.drop_table("refresh_token_sessions")

    op.drop_index("email_verification_tokens_token_hash_idx", table_name="email_verification_tokens")
    op.drop_index("email_verification_tokens_user_id_idx", table_name="email_verification_tokens")
    op.drop_table("email_verification_tokens")

    op.drop_index("users_active_partnership_id_idx", table_name="users")
    op.drop_index("users_email_unique_idx", table_name="users")
    op.drop_table("users")
