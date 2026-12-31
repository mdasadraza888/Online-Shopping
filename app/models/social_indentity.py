from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from app.core.database import Base

if TYPE_CHECKING:
    from .user import User


class SocialIdentity(Base):
    __tablename__ = "social_identities"

    __table_args__=(
        UniqueConstraint(
            "provider",
            "provider_user_id",
            name="uq_social_provider_user"
        )
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    
    provider: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    provider_user_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    email_hmac: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    user: Mapped['User'] = relationship("User") 