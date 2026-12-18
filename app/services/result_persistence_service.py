
"""
Сервис сохранения импортированных результатов.

Отвечает за сохранение версий результатов
и обновление актуальных результатов события.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_participant import EventParticipant
from app.models.result import ResultImport, ResultVersion


def get_event_and_next_version(
    db: Session,
    event_id: int,
) -> tuple[Event, int]:
    """
    Находит событие и определяет следующий номер импорта.

    Проверяет, что активный импорт принадлежит этому событию.
    """

    event = (
        db.query(Event)
        .filter(Event.id == event_id)
        .first()
    )

    if event is None:
        raise ValueError("Событие не найдено.")

    # Проверяем ссылку на активную версию.
    if event.active_result_import_id is not None:
        active_import = (
            db.query(ResultImport)
            .filter(
                ResultImport.id == event.active_result_import_id
            )
            .first()
        )

        if active_import is None:
            raise ValueError(
                "Активная версия результатов не найдена."
            )

        if active_import.event_id != event.id:
            raise ValueError(
                "Активная версия принадлежит другому событию."
            )

    # Находим максимальный номер ранее созданной версии.
    max_version = (
        db.query(func.max(ResultImport.version))
        .filter(ResultImport.event_id == event.id)
        .scalar()
    )

    next_version = (max_version or 0) + 1

    return event, next_version


def create_result_import(
    db: Session,
    event_id: int,
    uploaded_by: int,
    file_name: str,
    version: int,
) -> ResultImport:
    """Создаёт запись о загрузке Excel-файла."""

    result_import = ResultImport(
        event_id=event_id,
        uploaded_by=uploaded_by,
        file_name=file_name,
        version=version,
    )

    db.add(result_import)
    db.flush()

    return result_import


def create_result_versions(
    db: Session,
    import_id: int,
    results: list[dict],
) -> None:
    """Сохраняет полный снимок результатов импорта."""

    versions = []

    for result in results:
        versions.append(
            ResultVersion(
                import_id=import_id,
                athlete_profile_id=result["athlete_profile_id"],
                start_number=result["start_number"],
                place=result["place"],
                attendance=True,
                attempt_1_time=result["attempt_1_time"],
                attempt_1_penalty=result["attempt_1_penalty"] or 0,
                attempt_1_status=result["attempt_1_status"],
                attempt_2_time=result["attempt_2_time"],
                attempt_2_penalty=result["attempt_2_penalty"] or 0,
                attempt_2_status=result["attempt_2_status"],
                best_lap_time=None,
                result_time=result["result_time"],
                result_percent=result["result_percent"],
                points=result["points"],
            )
        )

    db.add_all(versions)
    db.flush()


def replace_event_participants(
    db: Session,
    event_id: int,
    results: list[dict],
) -> None:
    """Заменяет актуальные результаты участников события."""

    db.query(EventParticipant).filter(
        EventParticipant.event_id == event_id
    ).delete(synchronize_session=False)

    participants = []

    for result in results:
        participants.append(
            EventParticipant(
                event_id=event_id,
                athlete_profile_id=result["athlete_profile_id"],
                start_number=result["start_number"],
                place=result["place"],
                attendance=True,
                attempt_1_time=result["attempt_1_time"],
                attempt_1_penalty=result["attempt_1_penalty"] or 0,
                attempt_1_status=result["attempt_1_status"],
                attempt_2_time=result["attempt_2_time"],
                attempt_2_penalty=result["attempt_2_penalty"] or 0,
                attempt_2_status=result["attempt_2_status"],
                best_lap_time=None,
                result_time=result["result_time"],
                result_percent=result["result_percent"],
                points=result["points"],
            )
        )

    db.add_all(participants)
    db.flush()


def save_imported_results(
    db: Session,
    event_id: int,
    uploaded_by: int,
    file_name: str,
    results: list[dict],
) -> ResultImport:
    """Сохраняет импорт и обновляет актуальные результаты события."""

    try:
        event, next_version = get_event_and_next_version(
            db,
            event_id,
        )

        result_import = create_result_import(
            db=db,
            event_id=event_id,
            uploaded_by=uploaded_by,
            file_name=file_name,
            version=next_version,
        )

        create_result_versions(
            db=db,
            import_id=result_import.id,
            results=results,
        )

        replace_event_participants(
            db=db,
            event_id=event_id,
            results=results,
        )

        event.active_result_import_id = result_import.id
        event.status = "completed"

        db.commit()
        db.refresh(result_import)

        return result_import

    except Exception:
        db.rollback()
        raise