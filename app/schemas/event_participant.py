
"""
Pydantic-схемы участников событий.

Определяют формат данных участников
и их результатов при получении через API.
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class EventParticipantResponse(BaseModel):
    id: int
    event_id: int
    athlete_profile_id: int

    name: str
    surname: str | None
    photo_url: str | None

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

    model_config = ConfigDict(from_attributes=True)

