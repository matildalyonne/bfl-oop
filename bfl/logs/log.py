"""OWNER #4 - LOGS.  File: abstract Log (mirrors the `log` parent table).

MILESTONES you can claim here: 3 (inheritance + reuse), 4 (polymorphism: cost() / describe()).

  * timestamp defaults to clock.now() (never datetime.now())
  * logged_by is a Staff object
  * subclasses MUST provide cost() -> int (UGX) and describe() -> str
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from bfl.core.base import Describable, Entity


class Log(Entity, Describable, ABC):
    _id_scope = "log"

    def __init__(self, *, logged_by, timestamp: datetime | None = None,
                 log_id: int | None = None) -> None:
        super().__init__(log_id)
        # TODO(#4): validate + store; read-only properties timestamp, logged_by
        raise NotImplementedError("TODO #4")

    @abstractmethod
    def cost(self) -> int: ...
