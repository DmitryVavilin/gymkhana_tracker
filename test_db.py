"""
Тест подключения к базе данных.

Проверяет доступность PostgreSQL
и создание таблиц на основе SQLAlchemy-моделей.
"""

from app.database import engine, Base
from app.models.user import User
from app.models.training import Training

print("Подключение к базе:", engine.url.database)

Base.metadata.create_all(bind=engine)

print("Таблицы в metadata:", Base.metadata.tables.keys())
print("Таблицы успешно созданы!")