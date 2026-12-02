"""OWNER #4 - LOGS.  File: abstract Log (mirrors the `log` parent table).

MILESTONES you can claim here: 3 (inheritance + reuse), 4 (polymorphism: cost() / describe()).

  * timestamp defaults to clock.now() (never datetime.now())
  * logged_by is a Staff object
  * subclasses MUST provide cost() -> int (UGX) and describe() -> str
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from bfl.core import clock
from bfl.core.base import Describable, Entity
from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_positive
from bfl.people import Staff


class Log(Entity, Describable, ABC):
    _id_scope = "log"

    def __init__(self, *, logged_by, timestamp: datetime | None = None,
                 log_id: int | None = None) -> None:
        if not isinstance(logged_by, Staff):
            raise ValidationError(
                f"logged_by must be a Staff object, got {type(logged_by).__name__}."
            )

        if timestamp is None:
            timestamp = clock.now()
        if not isinstance(timestamp, datetime):
            raise ValidationError("timestamp must be a date and time.")
        if timestamp.tzinfo is not None:
            raise ValidationError("timestamp must not carry a timezone.")

        if log_id is not None:
            if isinstance(log_id, bool) or not isinstance(log_id, int):
                raise ValidationError("log id must be a whole number.")
            require_positive(log_id, "log id")

        super().__init__(log_id)
        self._timestamp = timestamp
        self._logged_by = logged_by

    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    @property
    def logged_by(self) -> Staff:
        return self._logged_by

    @abstractmethod
    def cost(self) -> int: ...
