"""
Модуль авторизации приложения.

Создаёт JWT-токены для пользователей
и определяет срок их действия.
"""

import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = "gymkhana_tracker_secret_key_change_later"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(user_id: int):
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token
