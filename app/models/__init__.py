"""
Центральный импорт моделей базы данных.
"""

from app.models.athlete import AthleteProfile as AthleteProfile
from app.models.event import Event as Event
from app.models.event_participant import EventParticipant as EventParticipant
from app.models.result import (
    ResultHistory as ResultHistory,
)
from app.models.result import (
    ResultImport as ResultImport,
)
from app.models.result import (
    ResultVersion as ResultVersion,
)
from app.models.training import Training as Training
from app.models.user import User as User
