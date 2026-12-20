
from sqlalchemy import text


def test_database_connection_uses_test_database(db_session):
    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "gymkhana_tracker_test"
