from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.athlete import AthleteProfile
from app.models.event import Event
from app.models.user import User
from app.services.result_persistence_service import (
    correct_athlete_result,
    save_imported_results,
)


@pytest.fixture
def api_client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    def client_as(user):
        app.dependency_overrides[get_current_user] = lambda: user
        return TestClient(app)

    yield client_as

    app.dependency_overrides.clear()


def create_event_with_result(db_session):
    organizer = User(
        name="Organizer",
        email="organizer_permissions@example.com",
        password="test-password",
        role="organizer",
    )
    athlete_user = User(
        name="Athlete",
        email="athlete_permissions@example.com",
        password="test-password",
        role="user",
    )

    db_session.add_all([organizer, athlete_user])
    db_session.flush()

    athlete = AthleteProfile(
        user_id=athlete_user.id,
        start_number="501",
    )
    db_session.add(athlete)
    db_session.flush()

    event = Event(
        title="Permission test",
        event_type="competition",
        status="planned",
        date=datetime.now(UTC),
        location="Samara",
        created_by=organizer.id,
    )
    db_session.add(event)
    db_session.flush()

    results = [
        {
            "athlete_profile_id": athlete.id,
            "start_number": "501",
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

    save_imported_results(
        db=db_session,
        event_id=event.id,
        uploaded_by=organizer.id,
        file_name="permissions_test.xlsx",
        results=results,
    )

    return organizer, athlete, event


def test_organizer_can_correct_own_event(db_session, api_client):
    organizer, athlete, event = create_event_with_result(db_session)

    with api_client(organizer) as client:
        response = client.patch(
            f"/events/{event.id}/results/{athlete.id}",
            json={"place": 2},
        )

    assert response.status_code == 200
    assert response.json()["place"] == 2


def test_organizer_cannot_correct_foreign_event(db_session, api_client):
    _, athlete, event = create_event_with_result(db_session)

    another_organizer = User(
        name="Another Organizer",
        email="another_organizer_permissions@example.com",
        password="test-password",
        role="organizer",
    )
    db_session.add(another_organizer)
    db_session.flush()

    with api_client(another_organizer) as client:
        response = client.patch(
            f"/events/{event.id}/results/{athlete.id}",
            json={"place": 2},
        )

    assert response.status_code == 403


def test_admin_can_correct_foreign_event(db_session, api_client):
    _, athlete, event = create_event_with_result(db_session)

    admin = User(
        name="Administrator",
        email="admin_permissions@example.com",
        password="test-password",
        role="admin",
    )
    db_session.add(admin)
    db_session.flush()

    with api_client(admin) as client:
        response = client.patch(
            f"/events/{event.id}/results/{athlete.id}",
            json={"place": 2},
        )

    assert response.status_code == 200
    assert response.json()["place"] == 2


def test_regular_user_cannot_correct_event(db_session, api_client):
    _, athlete, event = create_event_with_result(db_session)

    regular_user = User(
        name="Regular User",
        email="regular_user_permissions@example.com",
        password="test-password",
        role="user",
    )
    db_session.add(regular_user)
    db_session.flush()

    with api_client(regular_user) as client:
        response = client.patch(
            f"/events/{event.id}/results/{athlete.id}",
            json={"place": 2},
        )

    assert response.status_code == 403


def test_athlete_result_history_returns_manual_corrections(
    db_session,
    api_client,
):
    organizer, athlete, event = create_event_with_result(db_session)

    correct_athlete_result(
        db=db_session,
        event_id=event.id,
        athlete_profile_id=athlete.id,
        changed_by=organizer.id,
        corrections={"place": 2},
    )

    with api_client(organizer) as client:
        response = client.get(f"/events/{event.id}/results/{athlete.id}/history")

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 1
    assert history[0]["field_name"] == "place"
    assert history[0]["old_value"] == "1"
    assert history[0]["new_value"] == "2"
    assert history[0]["changed_by"] == organizer.id
    assert history[0]["changed_at"] is not None


def test_organizer_can_view_edited_athletes(db_session, api_client):
    organizer, athlete, event = create_event_with_result(db_session)

    correct_athlete_result(
        db=db_session,
        event_id=event.id,
        athlete_profile_id=athlete.id,
        changed_by=organizer.id,
        corrections={"place": 2},
    )

    with api_client(organizer) as client:
        response = client.get(f"/events/{event.id}/results/edited-athletes")

    assert response.status_code == 200
    assert response.json() == [athlete.id]


def test_admin_can_view_edited_athletes(db_session, api_client):
    organizer, athlete, event = create_event_with_result(db_session)

    correct_athlete_result(
        db=db_session,
        event_id=event.id,
        athlete_profile_id=athlete.id,
        changed_by=organizer.id,
        corrections={"place": 2},
    )

    admin = User(
        name="Administrator",
        email="admin_edited_athletes@example.com",
        password="test-password",
        role="admin",
    )
    db_session.add(admin)
    db_session.flush()

    with api_client(admin) as client:
        response = client.get(f"/events/{event.id}/results/edited-athletes")

    assert response.status_code == 200
    assert response.json() == [athlete.id]


def test_foreign_organizer_cannot_view_edited_athletes(db_session, api_client):
    _, _, event = create_event_with_result(db_session)

    another_organizer = User(
        name="Another Organizer",
        email="another_edited_athletes@example.com",
        password="test-password",
        role="organizer",
    )
    db_session.add(another_organizer)
    db_session.flush()

    with api_client(another_organizer) as client:
        response = client.get(f"/events/{event.id}/results/edited-athletes")

    assert response.status_code == 403


def test_regular_user_cannot_view_edited_athletes(db_session, api_client):
    _, _, event = create_event_with_result(db_session)

    regular_user = User(
        name="Regular User",
        email="user_edited_athletes@example.com",
        password="test-password",
        role="user",
    )
    db_session.add(regular_user)
    db_session.flush()

    with api_client(regular_user) as client:
        response = client.get(f"/events/{event.id}/results/edited-athletes")

    assert response.status_code == 403
