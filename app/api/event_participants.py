"""
API участников событий.

Предоставляет публичный просмотр участников
и их результатов в рамках конкретного события.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.athlete import AthleteProfile
from app.models.event import Event
from app.models.event_participant import EventParticipant
from app.models.user import User
from app.schemas.event_participant import EventParticipantResponse

router = APIRouter(prefix="/events", tags=["Event Participants"])


@router.get(
    "/{event_id}/participants/",
    response_model=list[EventParticipantResponse],
)
def get_event_participants(
    event_id: int,
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    participants = (
        db.query(
            EventParticipant,
            User.name,
            AthleteProfile.surname,
            AthleteProfile.surname_public,
            AthleteProfile.photo_url,
        )
        .join(
            AthleteProfile,
            EventParticipant.athlete_profile_id == AthleteProfile.id,
        )
        .join(User, AthleteProfile.user_id == User.id)
        .filter(EventParticipant.event_id == event_id)
        .order_by(EventParticipant.start_number)
        .all()
    )

    result = []

    for participant, name, surname, surname_public, photo_url in participants:
        result.append(
            {
                "id": participant.id,
                "event_id": participant.event_id,
                "athlete_profile_id": participant.athlete_profile_id,
                "name": name,
                "surname": surname if surname_public else None,
                "photo_url": photo_url,
                "start_number": participant.start_number,
                "place": participant.place,
                "attendance": participant.attendance,
                "attempt_1_time": participant.attempt_1_time,
                "attempt_1_penalty": participant.attempt_1_penalty,
                "attempt_1_status": participant.attempt_1_status,
                "attempt_2_time": participant.attempt_2_time,
                "attempt_2_penalty": participant.attempt_2_penalty,
                "attempt_2_status": participant.attempt_2_status,
                "best_lap_time": participant.best_lap_time,
                "result_time": participant.result_time,
                "result_percent": participant.result_percent,
                "points": participant.points,
            }
        )

    return result
