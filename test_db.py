"""
Тест подключения к базе данных.

Проверяет доступность PostgreSQL
и создание таблиц на основе SQLAlchemy-моделей.
"""

from app.database import engine, Base
from app.models.user import User

Base.metadata.create_all(bind=engine)

print("Таблицы успешно созданы!")
