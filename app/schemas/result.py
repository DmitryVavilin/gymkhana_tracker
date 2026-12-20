
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ResultImportResponse(BaseModel):
    """Информация об импорте результатов."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    version: int
    uploaded_by: int
    uploaded_at: datetime
    file_name: str


class ResultVersionResponse(BaseModel):
    """Результат спортсмена в конкретной версии импорта."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    import_id: int
    athlete_profile_id: int
    start_number: str
    place: int | None
    attendance: bool

    attempt_1_time: int | None
    attempt_1_penalty: int
    attempt_1_status: str

    attempt_2_time: int | None
    attempt_2_penalty: int
    attempt_2_status: str

    best_lap_time: int | None
    result_time: int | None
    result_percent: Decimal | None
    points: Decimal | None


class ResultCorrectionRequest(BaseModel):
    """Данные для ручного исправления результата спортсмена."""

    model_config = ConfigDict(extra="forbid")

    start_number: str | None = None
    place: int | None = None
    attendance: bool | None = None

    attempt_1_time: int | None = None
    attempt_1_penalty: int | None = None
    attempt_1_status: str | None = None

    attempt_2_time: int | None = None
    attempt_2_penalty: int | None = None
    attempt_2_status: str | None = None

    best_lap_time: int | None = None
    result_time: int | None = None
    result_percent: Decimal | None = None
    points: Decimal | None = None
