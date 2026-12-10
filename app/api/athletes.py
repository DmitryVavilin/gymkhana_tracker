"""
API спортивных профилей.

Позволяет получать и редактировать
спортивный профиль авторизованного пользователя.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.athlete import AthleteProfile
from app.schemas.athlete import (
    AthleteProfileUpdate,
    AthleteProfileResponse
)


router = APIRouter(
    prefix="/athletes",
    tags=["Athletes"]
)


@router.get("/me", response_model=AthleteProfileResponse)
def get_my_athlete_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    profile = db.query(AthleteProfile).filter(
        AthleteProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Athlete profile not found"
        )

    return profile


@router.put("/me", response_model=AthleteProfileResponse)
def update_my_athlete_profile(
    profile_data: AthleteProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    profile = db.query(AthleteProfile).filter(
        AthleteProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Athlete profile not found"
        )

    update_data = profile_data.model_dump(exclude_unset=True)

    nullable_fields = {
        "surname",
        "date_of_birth",
        "city",
        "photo_url"
    }

    for field, value in update_data.items():
        if value is not None or field in nullable_fields:
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile