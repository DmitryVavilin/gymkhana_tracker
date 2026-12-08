"""
Тест Pydantic-схем пользователя.

Проверяет создание объекта UserCreate
и валидацию входных данных пользователя.
"""

from app.schemas.user import UserCreate

user = UserCreate(
    name="Dmitry",
    email="test@mail.com",
    password="12345678"
)

print(user)
