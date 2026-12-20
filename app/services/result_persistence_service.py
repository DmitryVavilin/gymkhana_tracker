
"""
Сервис сохранения импортированных результатов.

Отвечает за сохранение версий результатов
и обновление актуальных результатов события.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.event_participant import EventParticipant
from app.models.result import ResultHistory, ResultImport, ResultVersion


def get_event_and_next_version(
    db: Session,
    event_id: int,
) -> tuple[Event, int]:
    """Находит событие и определяет следующий номер импорта."""

    event = db.query(Event).filter(Event.id == event_id).first()

    if event is None:
        raise ValueError("Событие не найдено.")

    if event.active_result_import_id is not None:
        active_import = (
            db.query(ResultImport)
            .filter(ResultImport.id == event.active_result_import_id)
            .first()
        )

        if active_import is None:
            raise ValueError("Активная версия результатов не найдена.")

        if active_import.event_id != event.id:
            raise ValueError("Активная версия принадлежит другому событию.")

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
        event, next_version = get_event_and_next_version(db, event_id)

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


def rollback_results(
    db: Session,
    event_id: int,
    version: int,
) -> ResultImport:
    """Восстанавливает актуальные результаты из выбранной версии."""

    try:
        event = db.query(Event).filter(Event.id == event_id).first()

        if event is None:
            raise ValueError("Событие не найдено.")

        result_import = (
            db.query(ResultImport)
            .filter(
                ResultImport.event_id == event_id,
                ResultImport.version == version,
            )
            .first()
        )

        if result_import is None:
            raise ValueError("Версия результатов не найдена.")

        if event.active_result_import_id == result_import.id:
            raise ValueError("Эта версия уже активна.")

        snapshots = (
            db.query(ResultVersion)
            .filter(ResultVersion.import_id == result_import.id)
            .all()
        )

        db.query(EventParticipant).filter(
            EventParticipant.event_id == event_id
        ).delete(synchronize_session=False)

        participants = [
            EventParticipant(
                event_id=event_id,
                athlete_profile_id=item.athlete_profile_id,
                start_number=item.start_number,
                place=item.place,
                attendance=item.attendance,
                attempt_1_time=item.attempt_1_time,
                attempt_1_penalty=item.attempt_1_penalty,
                attempt_1_status=item.attempt_1_status,
                attempt_2_time=item.attempt_2_time,
                attempt_2_penalty=item.attempt_2_penalty,
                attempt_2_status=item.attempt_2_status,
                best_lap_time=item.best_lap_time,
                result_time=item.result_time,
                result_percent=item.result_percent,
                points=item.points,
            )
            for item in snapshots
        ]

        db.add_all(participants)

        event.active_result_import_id = result_import.id

        db.commit()
        db.refresh(result_import)

        return result_import

    except Exception:
        db.rollback()
        raise


def correct_athlete_result(
    db: Session,
    event_id: int,
    athlete_profile_id: int,
    changed_by: int,
    corrections: dict,
) -> ResultVersion:
    """
    Исправляет результат спортсмена в активной версии.

    Каждое изменённое поле записывается в историю.
    Предыдущие версии импорта не изменяются.
    """

    try:
        if not corrections:
            raise ValueError("Не переданы поля для исправления.")
        non_nullable_fields = {
            "start_number",
            "attendance",
            "attempt_1_penalty",
            "attempt_1_status",
            "attempt_2_penalty",
            "attempt_2_status",
        }

        for field_name, new_value in corrections.items():
            if new_value is None and field_name in non_nullable_fields:
                raise ValueError(
                    f"Поле {field_name} не может быть пустым."
                )

        event = db.query(Event).filter(Event.id == event_id).first()

        if event is None:
            raise ValueError("Событие не найдено.")

        if event.active_result_import_id is None:
            raise ValueError("У события нет активной версии результатов.")

        result_import = (
            db.query(ResultImport)
            .filter(
                ResultImport.id == event.active_result_import_id,
                ResultImport.event_id == event_id,
            )
            .first()
        )

        if result_import is None:
            raise ValueError("Активная версия результатов не найдена.")

        result_version = (
            db.query(ResultVersion)
            .filter(
                ResultVersion.import_id == result_import.id,
                ResultVersion.athlete_profile_id == athlete_profile_id,
            )
            .first()
        )

        if result_version is None:
            raise ValueError("Результат спортсмена в активной версии не найден.")

        participant = (
            db.query(EventParticipant)
            .filter(
                EventParticipant.event_id == event_id,
                EventParticipant.athlete_profile_id == athlete_profile_id,
            )
            .first()
        )

        if participant is None:
            raise ValueError("Актуальная запись участника не найдена.")

        # Эти поля не допускают NULL в моделях.
        non_nullable_fields = {
            "start_number",
            "attendance",
            "attempt_1_penalty",
            "attempt_1_status",
            "attempt_2_penalty",
            "attempt_2_status",
        }

        for field_name, new_value in corrections.items():
            if new_value is None and field_name in non_nullable_fields:
                raise ValueError(
                    f"Поле {field_name} не может быть пустым."
                )

            old_value = getattr(result_version, field_name)

            if old_value == new_value:
                continue

            history = ResultHistory(
                result_version_id=result_version.id,
                field_name=field_name,
                old_value=str(old_value) if old_value is not None else None,
                new_value=str(new_value) if new_value is not None else None,
                changed_by=changed_by,
            )

            db.add(history)

            setattr(result_version, field_name, new_value)
            setattr(participant, field_name, new_value)

        db.commit()
        db.refresh(result_version)

        return result_version

    except Exception:
        db.rollback()
        raise
