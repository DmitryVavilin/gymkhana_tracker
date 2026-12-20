
from datetime import UTC, datetime
from decimal import Decimal

from app.models.athlete import AthleteProfile
from app.models.event import Event
from app.models.event_participant import EventParticipant
from app.models.result import ResultImport, ResultVersion
from app.models.user import User
from app.services.result_persistence_service import save_imported_results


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
        item for item in snapshots
        if item.athlete_profile_id == athlete_1.id
    )

    assert first_snapshot.start_number == "101"
    assert first_snapshot.place == 1
    assert first_snapshot.attempt_1_time == 1250
    assert first_snapshot.attempt_2_penalty == 1
    assert first_snapshot.points == Decimal("2.00")

    first_participant = next(
        item for item in participants
        if item.athlete_profile_id == athlete_1.id
    )

    assert first_participant.start_number == "101"
    assert first_participant.result_time == 1250
