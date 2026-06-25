from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


PAIR_STATUS_ACTIVE = "active"


class Pair(Base):
    __tablename__ = "pairs"
    __table_args__ = (
        CheckConstraint("user_a_id <> user_b_id", name="pairs_users_not_same_check"),
        CheckConstraint("status IN ('active', 'removed', 'blocked')", name="pairs_status_check"),
        Index("pairs_user_a_id_idx", "user_a_id"),
        Index("pairs_user_b_id_idx", "user_b_id"),
        Index("pairs_status_idx", "status"),
    )

    id: Mapped[UUID] = mapped_column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_a_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_b_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_a_code: Mapped[str] = mapped_column(String(8), nullable=False)
    user_b_code: Mapped[str] = mapped_column(String(8), nullable=False)
    active_wallpaper_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("wallpapers.id", ondelete="SET NULL"),
    )
    status: Mapped[str] = mapped_column(String(20), default=PAIR_STATUS_ACTIVE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
