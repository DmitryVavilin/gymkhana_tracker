from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.models.athlete import AthleteProfile
from app.models.event import Event
from app.models.event_participant import EventParticipant
from app.models.result import ResultHistory, ResultVersion
from app.models.user import User
from app.services.result_persistence_service import (
    correct_athlete_result,
    rollback_results,
    save_imported_results,
)


def test_save_imported_results_creates_full_snapshot(db_session):
    user_1 = User(
        name="Test User 1",
        email="result_test1@example.com",
        password="test-password",
        role="admin",
    )
    user_2 = User(
        name="Test User 2",
        email="result_test2@example.com",
        password="test-password",
        role="admin",
    )

    db_session.add_all([user_1, user_2])
    db_session.flush()

    athlete_1 = AthleteProfile(user_id=user_1.id, start_number="101")
    athlete_2 = AthleteProfile(user_id=user_2.id, start_number="102")

    db_session.add_all([athlete_1, athlete_2])
    db_session.flush()

    event = Event(
        title="Test competition",
        event_type="competition",
        status="planned",
        date=datetime.now(UTC),
        location="Samara",
        created_by=user_1.id,
    )

    db_session.add(event)
    db_session.flush()

    results = [
        {
            "athlete_profile_id": athlete_1.id,
            "start_number": "101",
            "place": 1,
            "attempt_1_time": 1250,
            "attempt_1_penalty": 0,
            "attempt_1_status": "OK",
            "attempt_2_time": 1260,
            "attempt_2_penalty": 1,
            "attempt_2_status": "OK",
            "result_time": 1250,
            "result_percent": Decimal("100.000"),
            "points": Decimal("2.00"),
        },
        {
            "athlete_profile_id": athlete_2.id,
            "start_number": "102",
            "place": 2,
            "attempt_1_time": 1300,
            "attempt_1_penalty": 1,
            "attempt_1_status": "OK",
            "attempt_2_time": 1280,
            "attempt_2_penalty": 0,
            "attempt_2_status": "OK",
            "result_time": 1280,
            "result_percent": Decimal("102.400"),
            "points": Decimal("1.00"),
        },
    ]

    result_import = save_imported_results(
        db=db_session,
        event_id=event.id,
        uploaded_by=user_1.id,
        file_name="results.xlsx",
        results=results,
    )

    db_session.refresh(event)

    snapshots = (
        db_session.query(ResultVersion)
        .filter(ResultVersion.import_id == result_import.id)
        .all()
    )

    participants = (
        db_session.query(EventParticipant)
        .filter(EventParticipant.event_id == event.id)
        .all()
    )

    assert result_import.version == 1
    assert result_import.file_name == "results.xlsx"

    assert event.active_result_import_id == result_import.id
    assert event.status == "completed"

    assert len(snapshots) == 2
    assert len(participants) == 2

    first_snapshot = next(
        item for item in snapshots if item.athlete_profile_id == athlete_1.id
    )

    assert first_snapshot.start_number == "101"
    assert first_snapshot.place == 1
    assert first_snapshot.attempt_1_time == 1250
    assert first_snapshot.attempt_2_penalty == 1
    assert first_snapshot.points == Decimal("2.00")

    first_participant = next(
        item for item in participants if item.athlete_profile_id == athlete_1.id
    )

    assert first_participant.start_number == "101"
    assert first_participant.result_time == 1250

    # Выполняем второй импорт с изменёнными результатами.
    updated_results = [dict(result) for result in results]

    updated_results[0]["place"] = 2
    updated_results[0]["result_time"] = 1240
    updated_results[0]["points"] = Decimal("1.00")

    updated_results[1]["place"] = 1
    updated_results[1]["result_time"] = 1230
    updated_results[1]["points"] = Decimal("2.00")

    second_import = save_imported_results(
        db=db_session,
        event_id=event.id,
        uploaded_by=user_1.id,
        file_name="results_v2.xlsx",
        results=updated_results,
    )

    # Проверяем номер второго импорта.
    assert second_import.version == 2

    # Первая версия должна остаться неизменной.
    db_session.expire_all()

    first_snapshot = (
        db_session.query(ResultVersion)
        .filter(
            ResultVersion.import_id == result_import.id,
            ResultVersion.athlete_profile_id == athlete_1.id,
        )
        .one()
    )

    assert first_snapshot.place == 1
    assert first_snapshot.result_time == 1250
    assert first_snapshot.points == Decimal("2.00")

    # Вторая версия должна содержать новые результаты.
    second_snapshot = (
        db_session.query(ResultVersion)
        .filter(
            ResultVersion.import_id == second_import.id,
            ResultVersion.athlete_profile_id == athlete_1.id,
        )
        .one()
    )

    assert second_snapshot.place == 2
    assert second_snapshot.result_time == 1240
    assert second_snapshot.points == Decimal("1.00")

    # Активной должна стать вторая версия.
    db_session.refresh(event)
    assert event.active_result_import_id == second_import.id
    # Возвращаемся к первой версии.
    restored_import = rollback_results(
        db=db_session,
        event_id=event.id,
        version=1,
    )

    assert restored_import.id == result_import.id

    db_session.refresh(event)

    assert event.active_result_import_id == result_import.id

    # Проверяем восстановленные актуальные результаты.
    restored_participants = (
        db_session.query(EventParticipant)
        .filter(EventParticipant.event_id == event.id)
        .all()
    )

    assert len(restored_participants) == 2

    restored_first = next(
        item
        for item in restored_participants
        if item.athlete_profile_id == athlete_1.id
    )

    assert restored_first.place == 1
    assert restored_first.result_time == 1250
    assert restored_first.points == Decimal("2.00")

    # Повторный откат на уже активную версию должен вызвать ошибку.
    with pytest.raises(ValueError, match="Эта версия уже активна."):
        rollback_results(
            db=db_session,
            event_id=event.id,
            version=1,
        )


def test_correct_athlete_result_updates_active_version_and_history(db_session):
    user_1 = User(
        name="Correction Admin",
        email="correction_admin@example.com",
        password="test-password",
        role="admin",
    )
    user_2 = User(
        name="Correction Athlete",
        email="correction_athlete@example.com",
        password="test-password",
        role="user",
    )

    db_session.add_all([user_1, user_2])
    db_session.flush()

    athlete = AthleteProfile(
        user_id=user_2.id,
        start_number="201",
    )
    db_session.add(athlete)
    db_session.flush()

    event = Event(
        title="Correction test",
        event_type="competition",
        status="planned",
        date=datetime.now(UTC),
        location="Samara",
        created_by=user_1.id,
    )
    db_session.add(event)
    db_session.flush()

    results = [
        {
            "athlete_profile_id": athlete.id,
            "start_number": "201",
            "place": 1,
            "attempt_1_time": 1200,
            "attempt_1_penalty": 0,
            "attempt_1_status": "OK",
            "attempt_2_time": 1250,
            "attempt_2_penalty": 1,
            "attempt_2_status": "OK",
            "result_time": 1200,
            "result_percent": Decimal("100.000"),
            "points": Decimal("2.00"),
        }
    ]

    first_import = save_imported_results(
        db=db_session,
        event_id=event.id,
        uploaded_by=user_1.id,
        file_name="correction_v1.xlsx",
        results=results,
    )

    second_import = save_imported_results(
        db=db_session,
        event_id=event.id,
        uploaded_by=user_1.id,
        file_name="correction_v2.xlsx",
        results=results,
    )

    corrected = correct_athlete_result(
        db=db_session,
        event_id=event.id,
        athlete_profile_id=athlete.id,
        changed_by=user_1.id,
        corrections={
            "place": 2,
            "result_time": 1210,
            "points": Decimal("1.00"),
        },
    )

    assert corrected.import_id == second_import.id
    assert corrected.place == 2
    assert corrected.result_time == 1210
    assert corrected.points == Decimal("1.00")

    participant = (
        db_session.query(EventParticipant)
        .filter(
            EventParticipant.event_id == event.id,
            EventParticipant.athlete_profile_id == athlete.id,
        )
        .one()
    )

    assert participant.place == 2
    assert participant.result_time == 1210
    assert participant.points == Decimal("1.00")

    history = (
        db_session.query(ResultHistory)
        .filter(ResultHistory.result_version_id == corrected.id)
        .all()
    )

    assert len(history) == 3

    history_by_field = {item.field_name: item for item in history}

    assert history_by_field["place"].old_value == "1"
    assert history_by_field["place"].new_value == "2"

    assert history_by_field["result_time"].old_value == "1200"
    assert history_by_field["result_time"].new_value == "1210"

    assert history_by_field["points"].old_value == "2.00"
    assert history_by_field["points"].new_value == "1.00"

    for item in history:
        assert item.changed_by == user_1.id
        assert item.changed_at is not None

    # Первая версия не должна измениться.
    first_snapshot = (
        db_session.query(ResultVersion)
        .filter(
            ResultVersion.import_id == first_import.id,
            ResultVersion.athlete_profile_id == athlete.id,
        )
        .one()
    )

    assert first_snapshot.place == 1
    assert first_snapshot.result_time == 1200
    assert first_snapshot.points == Decimal("2.00")

    # Переключаемся на первую версию.
    restored_first_import = rollback_results(
        db=db_session,
        event_id=event.id,
        version=1,
    )

    assert restored_first_import.id == first_import.id

    # Возвращаемся ко второй версии с ручными исправлениями.
    restored_second_import = rollback_results(
        db=db_session,
        event_id=event.id,
        version=2,
    )

    assert restored_second_import.id == second_import.id

    # Проверяем, что ручные исправления сохранились.
    db_session.expire_all()

    restored_snapshot = (
        db_session.query(ResultVersion)
        .filter(
            ResultVersion.import_id == second_import.id,
            ResultVersion.athlete_profile_id == athlete.id,
        )
        .one()
    )

    assert restored_snapshot.place == 2
    assert restored_snapshot.result_time == 1210
    assert restored_snapshot.points == Decimal("1.00")

    restored_participant = (
        db_session.query(EventParticipant)
        .filter(
            EventParticipant.event_id == event.id,
            EventParticipant.athlete_profile_id == athlete.id,
        )
        .one()
    )

    assert restored_participant.place == 2
    assert restored_participant.result_time == 1210
    assert restored_participant.points == Decimal("1.00")

    # Повторная передача тех же значений не должна создавать историю.
    corrected_again = correct_athlete_result(
        db=db_session,
        event_id=event.id,
        athlete_profile_id=athlete.id,
        changed_by=user_1.id,
        corrections={
            "place": 2,
            "result_time": 1210,
            "points": Decimal("1.00"),
        },
    )

    assert corrected_again.id == corrected.id

    history_after_repeat = (
        db_session.query(ResultHistory)
        .filter(ResultHistory.result_version_id == corrected.id)
        .all()
    )

    assert len(history_after_repeat) == 3


def test_correct_athlete_result_rejects_empty_corrections(db_session):
    with pytest.raises(
        ValueError,
        match="Не переданы поля для исправления.",
    ):
        correct_athlete_result(
            db=db_session,
            event_id=1,
            athlete_profile_id=1,
            changed_by=1,
            corrections={},
        )


def test_correct_athlete_result_rejects_none_for_required_field(db_session):
    # Проверяем, что NULL запрещён для start_number.
    with pytest.raises(
        ValueError,
        match="Поле start_number не может быть пустым.",
    ):
        correct_athlete_result(
            db=db_session,
            event_id=1,
            athlete_profile_id=1,
            changed_by=1,
            corrections={"start_number": None},
        )
