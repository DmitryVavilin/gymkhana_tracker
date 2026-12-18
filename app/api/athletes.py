"""
API спортивных профилей.

Позволяет получать и редактировать
спортивный профиль авторизованного пользователя.
"""

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_admin_user, get_current_user
from app.models.athlete import AthleteProfile
from app.models.user import User
from app.schemas.athlete import (
    AthleteProfileResponse,
    AthleteProfileUpdate,
    AthletePublicResponse,
    AthleteStartNumberUpdate,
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

    nullable_fields = {"surname", "date_of_birth", "city"}

    for field, value in update_data.items():
        if value is not None or field in nullable_fields:
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile


@router.patch("/{athlete_id}/start-number", response_model=AthleteProfileResponse)
def update_athlete_start_number(
    athlete_id: int,
    start_number_data: AthleteStartNumberUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    profile = (
        db.query(AthleteProfile)
        .filter(AthleteProfile.id == athlete_id)
        .first()
    )

    if not profile:
        raise HTTPException(status_code=404, detail="Athlete profile not found")

    profile.start_number = start_number_data.start_number

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This start number is already assigned",
        )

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

    old_photo_url = profile.photo_url

    format_extensions = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp",
    }

    contents = await file.read()

    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Image size must not exceed 5 MB",
        )

    try:
        from io import BytesIO

        image = Image.open(BytesIO(contents))

        if image.format not in {"JPEG", "PNG", "WEBP"}:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, PNG and WEBP images are allowed",
            )

        image.verify()
        extension = format_extensions[image.format]

    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image",
        )

    filename = f"{uuid4()}{extension}"

    upload_dir = Path("uploads/athletes")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / filename
    file_path.write_bytes(contents)

    profile.photo_url = f"/uploads/athletes/{filename}"

    db.commit()
    db.refresh(profile)

    if old_photo_url and old_photo_url.startswith("/uploads/athletes/"):
        old_file_path = Path("uploads/athletes") / Path(old_photo_url).name

        try:
            old_file_path.unlink(missing_ok=True)
        except OSError:
            pass

    return profile