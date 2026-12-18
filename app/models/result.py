
"""
Модель импорта результатов.

Хранит информацию о загрузках Excel
и версиях результатов конкретного события.
"""
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ResultImport(Base):
    __tablename__ = "result_imports"

    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "version",
            name="uq_result_import_event_version",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id"),
        nullable=False,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    uploaded_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )



class ResultVersion(Base):
    """
    Снимок результатов одного спортсмена
    в рамках конкретной версии импорта.
    """

    __tablename__ = "result_versions"

    __table_args__ = (
        UniqueConstraint(
            "import_id",
            "athlete_profile_id",
            name="uq_result_version_athlete",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    import_id: Mapped[int] = mapped_column(
        ForeignKey("result_imports.id"),
        nullable=False,
    )

    athlete_profile_id: Mapped[int] = mapped_column(
        ForeignKey("athlete_profiles.id"),
        nullable=False,
    )

    start_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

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


class ResultHistory(Base):
    """
    История ручных изменений результатов спортсменов.
    """
    __tablename__ = "result_history"

    id: Mapped[int] = mapped_column(primary_key=True)

    result_version_id: Mapped[int] = mapped_column(
        ForeignKey("result_versions.id"),
        nullable=False,
    )

    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    old_value: Mapped[str | None] = mapped_column(String(255))
    new_value: Mapped[str | None] = mapped_column(String(255))

    changed_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )