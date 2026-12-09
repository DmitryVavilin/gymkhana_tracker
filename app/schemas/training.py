"""
Схемы тренировок.

Определяют формат данных при создании
и получении тренировок.
"""

from datetime import datetime
from pydantic import BaseModel


class TrainingCreate(BaseModel):
    title: str
    date: datetime
    location: str
    description: str | None = None


class TrainingResponse(BaseModel):
    id: int
    title: str
    date: datetime
    location: str
    description: str | None
    user_id: int

    model_config = {
        "from_attributes": True
    }
class TrainingUpdate(BaseModel):
    title: str
    date: datetime
    location: str
    description: str | None = None