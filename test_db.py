"""
Тест подключения к базе данных.

Проверяет доступность PostgreSQL
и создание таблиц на основе SQLAlchemy-моделей.
"""

import app.models  # noqa: F401
from app.database import Base, engine

print("Подключение к базе:", engine.url.database)

Base.metadata.create_all(bind=engine)

print("Таблицы в metadata:", Base.metadata.tables.keys())
print("Таблицы успешно созданы!")
