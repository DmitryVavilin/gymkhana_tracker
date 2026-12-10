"""
API спортивных профилей.

Позволяет получать и редактировать
спортивный профиль авторизованного пользователя.
"""

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.athlete import AthleteProfile
from app.models.user import User
from app.schemas.athlete import (
    AthleteProfileResponse,
    AthleteProfileUpdate,
    AthletePublicResponse,
)

router = APIRouter(prefix="/athletes", tags=["Athletes"])


@router.get("/me", response_model=AthleteProfileResponse)
def get_my_athlete_profile(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    profile = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.user_id == current_user.id)
        .first()
    )

    if not profile:
        raise HTTPException(status_code=404, detail="Athlete profile not found")

    return profile


@router.put("/me", response_model=AthleteProfileResponse)
def update_my_athlete_profile(
    profile_data: AthleteProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.user_id == current_user.id)
        .first()
    )

    if not profile:
        raise HTTPException(status_code=404, detail="Athlete profile not found")

    update_data = profile_data.model_dump(exclude_unset=True)

    nullable_fields = {"surname", "date_of_birth", "city", "photo_url"}

    for field, value in update_data.items():
        if value is not None or field in nullable_fields:
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile


@router.get("/{athlete_id}", response_model=AthletePublicResponse)
def get_public_athlete_profile(athlete_id: int, db: Session = Depends(get_db)):
    profile = (
        db.query(AthleteProfile)
        .join(User)
        .filter(AthleteProfile.id == athlete_id)
        .first()
    )

    if not profile:
        raise HTTPException(status_code=404, detail="Athlete profile not found")

    return {
        "id": profile.id,
        "name": profile.user.name,
        "surname": (profile.surname if profile.surname_public else None),
        "date_of_birth": (
            profile.date_of_birth if profile.date_of_birth_public else None
        ),
        "city": (profile.city if profile.city_public else None),
        "photo_url": profile.photo_url,
        "stats_public": profile.stats_public,
    }


@router.get("/", response_model=list[AthletePublicResponse])
def get_all_athletes(db: Session = Depends(get_db)):
    profiles = db.query(AthleteProfile).join(User).order_by(AthleteProfile.id).all()

    athletes = []

    for profile in profiles:
        athlete = {
            "id": profile.id,
            "name": profile.user.name,
            "surname": (profile.surname if profile.surname_public else None),
            "date_of_birth": (
                profile.date_of_birth if profile.date_of_birth_public else None
            ),
            "city": (profile.city if profile.city_public else None),
            "photo_url": profile.photo_url,
            "stats_public": profile.stats_public,
        }

        athletes.append(athlete)

    return athletes


@router.post("/me/photo", response_model=AthleteProfileResponse)
async def upload_athlete_photo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.user_id == current_user.id)
        .first()
    )

    if not profile:
        raise HTTPException(status_code=404, detail="Athlete profile not found")

    allowed_types = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, detail="Only JPG, PNG and WEBP images are allowed"
        )

    contents = await file.read()

    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image size must not exceed 5 MB")

    extension = allowed_types[file.content_type]
    filename = f"{uuid4()}{extension}"

    upload_dir = Path("uploads/athletes")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / filename
    file_path.write_bytes(contents)

    profile.photo_url = f"/uploads/athletes/{filename}"

    db.commit()
    db.refresh(profile)

    return profile
