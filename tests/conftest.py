
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# Загружаем настройки из .env в корне проекта.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
DATABASE_URL = os.getenv("DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("Не задан TEST_DATABASE_URL в .env")

test_db_name = make_url(TEST_DATABASE_URL).database
main_db_name = make_url(DATABASE_URL).database if DATABASE_URL else None

if test_db_name != "gymkhana_tracker_test":
    raise RuntimeError("Тесты разрешены только для gymkhana_tracker_test")

if test_db_name == main_db_name:
    raise RuntimeError("Тестовая и рабочая базы совпадают")

from app.database import Base  # noqa: E402
from app import models  # noqa: E402, F401


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()



import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# Загружаем настройки из .env в корне проекта.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
DATABASE_URL = os.getenv("DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("Не задан TEST_DATABASE_URL в .env")

test_db_name = make_url(TEST_DATABASE_URL).database
main_db_name = make_url(DATABASE_URL).database if DATABASE_URL else None

if test_db_name != "gymkhana_tracker_test":
    raise RuntimeError("Тесты разрешены только для gymkhana_tracker_test")

if test_db_name == main_db_name:
    raise RuntimeError("Тестовая и рабочая базы совпадают")

from app.database import Base  # noqa: E402
from app import models  # noqa: E402, F401


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(bind=connection)
    session.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(session, ended_transaction):
        if ended_transaction.nested and not session.in_nested_transaction():
            session.begin_nested()

    yield session

    session.close()
    transaction.rollback()
    connection.close()
