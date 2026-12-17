"""
Главный модуль приложения Gymkhana Tracker.

Создаёт приложение FastAPI и подключает маршруты API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.athletes import router as athletes_router
from app.api.event_participants import router as event_participants_router
from app.api.events import router as events_router
from app.api.trainings import router as trainings_router
from app.api.users import router as users_router

app = FastAPI(
    title="Gymkhana Tracker",
    description="Motorcycle Gymkhana Training API",
    version="0.1.0",
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users_router)
app.include_router(trainings_router)
app.include_router(athletes_router)
app.include_router(events_router)
app.include_router(event_participants_router)


@app.get("/")
def home():
    return {"message": "Gymkhana Tracker API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
