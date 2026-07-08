"""allow duplicate email verification hashes

Revision ID: 20260708_0004
Revises: 20260625_0003
Create Date: 2026-07-08 00:04:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "20260708_0004"
down_revision: Union[str, None] = "20260625_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_email_verification_tokens_token_hash",
        "email_verification_tokens",
        type_="unique",
    )


def downgrade() -> None:
    op.create_unique_constraint(
        "uq_email_verification_tokens_token_hash",
        "email_verification_tokens",
        ["token_hash"],
    )
