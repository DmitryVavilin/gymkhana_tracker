
"""
Pydantic-схемы событий.

Определяют формат и проверку данных
при создании, редактировании и получении событий.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    event_type: Literal["training", "competition"]
    date: datetime
    location: str = Field(min_length=1, max_length=255)
    description: str | None = None


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    date: datetime | None = None
    location: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class EventResponse(BaseModel):
    id: int
    title: str
    event_type: str
    status: str
    date: datetime
    location: str
    description: str | None
    created_by: int

    model_config = ConfigDict(from_attributes=True)
