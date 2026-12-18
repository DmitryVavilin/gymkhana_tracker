"""
Модель спортивного профиля.

Хранит персональные и спортивные данные
зарегистрированного участника Gymkhana Tracker.
"""

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class AthleteProfile(Base):
    __tablename__ = "athlete_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="athlete_profile")

    surname: Mapped[str | None] = mapped_column(String(100))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    city: Mapped[str | None] = mapped_column(String(100))
    photo_url: Mapped[str | None] = mapped_column(String(500))

    start_number: Mapped[str | None] = mapped_column(
        String(20),
        unique=True,
        nullable=True,
    )

    # Настройки приватности
    surname_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    date_of_birth_public: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    city_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    stats_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
