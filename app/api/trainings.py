
"""
API тренировок.

Обрабатывает создание, получение,
редактирование и удаление тренировок.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas.training import TrainingCreate, TrainingResponse, TrainingUpdate
from app.database import get_db
from app.models.training import Training
from app.models.user import User
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/trainings",
    tags=["Trainings"]
)


@router.get("/", response_model=list[TrainingResponse])
def get_trainings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Training).all()


@router.post("/", response_model=TrainingResponse)
def create_training(
    training_data: TrainingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create trainings"
        )

    new_training = Training(
        title=training_data.title,
        date=training_data.date,
        location=training_data.location,
        description=training_data.description,
        user_id=current_user.id
    )

    db.add(new_training)
    db.commit()
    db.refresh(new_training)

    return new_training


@router.put("/{training_id}", response_model=TrainingResponse)
def update_training(
    training_id: int,
    training_data: TrainingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can edit trainings"
        )

    training = db.query(Training).filter(
        Training.id == training_id
    ).first()

    if training is None:
        raise HTTPException(
            status_code=404,
            detail="Training not found"
        )

    training.title = training_data.title
    training.date = training_data.date
    training.location = training_data.location
    training.description = training_data.description

    db.commit()
    db.refresh(training)

    return training


@router.delete("/{training_id}")
def delete_training(
    training_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only administrators can delete trainings"
        )

    training = db.query(Training).filter(
        Training.id == training_id
    ).first()

    if training is None:
        raise HTTPException(
            status_code=404,
            detail="Training not found"
        )

    db.delete(training)
    db.commit()

    return {"message": "Training deleted successfully"}
