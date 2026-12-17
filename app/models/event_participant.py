
"""
Модель участника события.

Хранит участие спортсмена в конкретном событии,
его стартовый номер и результаты двух попыток.
"""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.athlete import AthleteProfile
    from app.models.event import Event


class EventParticipant(Base):
    __tablename__ = "event_participants"

    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "athlete_profile_id",
            name="uq_event_participant_athlete",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id"),
        nullable=False,
    )

    athlete_profile_id: Mapped[int] = mapped_column(
        ForeignKey("athlete_profiles.id"),
        nullable=False,
    )

    event: Mapped["Event"] = relationship()
    athlete_profile: Mapped["AthleteProfile"] = relationship()

    start_number: Mapped[str] = mapped_column(String(20), nullable=False)
    place: Mapped[int | None] = mapped_column(Integer)

    attendance: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    attempt_1_time: Mapped[int | None] = mapped_column(Integer)
    attempt_1_penalty: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    attempt_1_status: Mapped[str] = mapped_column(
        String(10),
        default="DSQ",
        nullable=False,
    )

    attempt_2_time: Mapped[int | None] = mapped_column(Integer)
    attempt_2_penalty: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    attempt_2_status: Mapped[str] = mapped_column(
        String(10),
        default="DSQ",
        nullable=False,
    )

    best_lap_time: Mapped[int | None] = mapped_column(Integer)
    result_time: Mapped[int | None] = mapped_column(Integer)

    result_percent: Mapped[Decimal | None] = mapped_column(
        Numeric(8, 3)
    )

    points: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2)
    )

