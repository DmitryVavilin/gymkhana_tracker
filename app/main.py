"""
Главный модуль приложения Gymkhana Tracker.

Создаёт приложение FastAPI, подключает маршруты API
и содержит базовые служебные endpoints.
"""


from fastapi import FastAPI
from app.api.trainings import router as trainings_router
from app.api.users import router as users_router


app = FastAPI(
    title="Gymkhana Tracker",
    description="Motorcycle Gymkhana Training API",
    version="0.1.0"
)

app.include_router(users_router)
app.include_router(trainings_router)


@app.get("/")
def home():
    return {
        "message": "Gymkhana Tracker API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }
