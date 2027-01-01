"""
API событий.

Обрабатывает создание, просмотр,
редактирование и отмену тренировок и соревнований.
"""

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.event import Event
from app.models.result import ResultHistory, ResultImport, ResultVersion
from app.models.user import User
from app.schemas.event import EventCreate, EventResponse, EventUpdate
from app.schemas.result import (
    ResultCorrectionRequest,
    ResultImportResponse,
    ResultVersionResponse,
)
from app.services.result_persistence_service import (
    correct_athlete_result,
    rollback_results,
    save_imported_results,
)
from app.services.result_service import prepare_excel_results

router = APIRouter(prefix="/events", tags=["Events"])


def check_event_permission(event: Event, user: User):
    if user.role == "admin":
        return

    if user.role == "organizer" and event.created_by == user.id:
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to manage this event",
    )


@router.get("/", response_model=list[EventResponse])
def get_events(db: Session = Depends(get_db)):
    return db.query(Event).order_by(Event.date).all()


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return event


@router.get(
    "/{event_id}/results/versions",
    response_model=list[ResultImportResponse],
)
def get_result_versions(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Возвращает список всех версий результатов события."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    return (
        db.query(ResultImport)
        .filter(ResultImport.event_id == event_id)
        .order_by(ResultImport.version)
        .all()
    )


@router.get(
    "/{event_id}/results/versions/{version}",
    response_model=list[ResultVersionResponse],
)
def get_result_version(
    event_id: int,
    version: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Возвращает результаты конкретной версии импорта."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    result_import = (
        db.query(ResultImport)
        .filter(
            ResultImport.event_id == event_id,
            ResultImport.version == version,
        )
        .first()
    )

    if result_import is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result version not found",
        )

    return (
        db.query(ResultVersion)
        .filter(ResultVersion.import_id == result_import.id)
        .order_by(
            ResultVersion.place.asc().nullslast(),
            ResultVersion.athlete_profile_id,
        )
        .all()
    )


@router.get(
    "/{event_id}/results/{athlete_profile_id}/history",
)
def get_athlete_result_history(
    event_id: int,
    athlete_profile_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Возвращает историю ручных изменений результата спортсмена."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    history = (
        db.query(ResultHistory)
        .join(ResultVersion)
        .filter(
            ResultVersion.athlete_profile_id == athlete_profile_id,
            ResultVersion.import_id.in_(
                db.query(ResultImport.id).filter(ResultImport.event_id == event_id)
            ),
        )
        .order_by(ResultHistory.changed_at.desc())
        .all()
    )

    return [
        {
            "field_name": item.field_name,
            "old_value": item.old_value,
            "new_value": item.new_value,
            "changed_by": item.changed_by,
            "changed_at": item.changed_at,
        }
        for item in history
    ]


@router.get("/{event_id}/results/edited-athletes")
def get_edited_athletes(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Возвращает ID спортсменов с ручными исправлениями."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    edited_athletes = (
        db.query(ResultVersion.athlete_profile_id)
        .join(ResultHistory)
        .join(ResultImport)
        .filter(ResultImport.event_id == event_id)
        .distinct()
        .all()
    )

    return [athlete_id for (athlete_id,) in edited_athletes]


@router.post("/", response_model=EventResponse, status_code=201)
def create_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {"organizer", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organizers and administrators can create events",
        )

    new_event = Event(
        title=event_data.title,
        event_type=event_data.event_type,
        date=event_data.date,
        location=event_data.location,
        description=event_data.description,
        created_by=current_user.id,
    )

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return new_event


@router.patch("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    event_data: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    update_data = event_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field != "description" and value is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{field} cannot be null",
            )

        setattr(event, field, value)

    db.commit()
    db.refresh(event)

    return event


@router.post("/{event_id}/cancel", response_model=EventResponse)
def cancel_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    if event.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completed events cannot be cancelled",
        )

    if event.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event is already cancelled",
        )

    event.status = "cancelled"

    db.commit()
    db.refresh(event)

    return event


@router.post("/{event_id}/results/import")
async def import_event_results(
    event_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    if event.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot import results into a cancelled event",
        )

    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .xlsx files are supported",
        )

    file_content = await file.read()

    if not file_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    try:
        results = prepare_excel_results(file_content, db)

        result_import = save_imported_results(
            db=db,
            event_id=event_id,
            uploaded_by=current_user.id,
            file_name=file.filename,
            results=results,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return {
        "message": "Results imported successfully",
        "event_id": event_id,
        "import_id": result_import.id,
        "version": result_import.version,
    }


@router.post("/{event_id}/results/rollback/{version}")
def rollback_event_results(
    event_id: int,
    version: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    try:
        result_import = rollback_results(
            db=db,
            event_id=event_id,
            version=version,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    return {
        "message": "Results restored successfully",
        "event_id": event_id,
        "import_id": result_import.id,
        "version": result_import.version,
    }


@router.patch(
    "/{event_id}/results/{athlete_profile_id}",
    response_model=ResultVersionResponse,
)
def correct_event_result(
    event_id: int,
    athlete_profile_id: int,
    corrections: ResultCorrectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Исправляет результат спортсмена в активной версии события."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    check_event_permission(event, current_user)

    correction_data = corrections.model_dump(exclude_unset=True)

    try:
        result = correct_athlete_result(
            db=db,
            event_id=event_id,
            athlete_profile_id=athlete_profile_id,
            changed_by=current_user.id,
            corrections=correction_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return result
