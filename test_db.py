"""
Тест подключения к базе данных.

Проверяет доступность PostgreSQL
и создание таблиц на основе SQLAlchemy-моделей.
"""

from app.database import Base, engine
from app.models.athlete import AthleteProfile  # noqa: F401
from app.models.training import Training  # noqa: F401
from app.models.user import User  # noqa: F401

print("Подключение к базе:", engine.url.database)

Base.metadata.create_all(bind=engine)

print("Таблицы в metadata:", Base.metadata.tables.keys())
print("Таблицы успешно созданы!")
