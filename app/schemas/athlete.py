"""
Pydantic-схемы спортивного профиля.

Проверяют данные, которые пользователь
передаёт при редактировании профиля.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict


class AthleteProfileUpdate(BaseModel):
    surname: str | None = None
    date_of_birth: date | None = None
    city: str | None = None

    surname_public: bool | None = None
    date_of_birth_public: bool | None = None
    city_public: bool | None = None
    stats_public: bool | None = None


class AthleteStartNumberUpdate(BaseModel):
    start_number: str | None = None


class AthleteProfileResponse(BaseModel):
    id: int
    user_id: int

    surname: str | None
    date_of_birth: date | None
    city: str | None
    photo_url: str | None
    start_number: str | None

    surname_public: bool
    date_of_birth_public: bool
    city_public: bool
    stats_public: bool

    model_config = ConfigDict(from_attributes=True)


class AthletePublicResponse(BaseModel):
    id: int
    name: str
    surname: str | None = None
    date_of_birth: date | None = None
    city: str | None = None
    photo_url: str | None = None
    stats_public: bool
