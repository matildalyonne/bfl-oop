"""Base classes everyone inherits from."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar


class Describable(ABC):
    """Anything that can explain itself in one line. Shared polymorphic interface."""

    @abstractmethod
    def describe(self) -> str: ...


class Entity(ABC):
    """Gives every domain object an auto-incremented id, equality by id, and a repr.

    Classes in one hierarchy share a counter by setting the same `_id_scope`
    (e.g. Staff, Driver and Mechanic all use "staff", mirroring staff.staffID).
    """

    _id_scope: ClassVar[str | None] = None
    _counters: ClassVar[dict[str, int]] = {}

    def __init__(self, entity_id: int | None = None) -> None:
        scope = self._scope()
        if entity_id is None:
            entity_id = Entity._counters.get(scope, 0) + 1
        elif entity_id <= 0:
            raise ValueError("entity id must be positive")
        Entity._counters[scope] = max(Entity._counters.get(scope, 0), entity_id)
        self._id = entity_id

    @classmethod
    def _scope(cls) -> str:
        return cls._id_scope or cls.__name__

    @property
    def id(self) -> int:
        return self._id

    @classmethod
    def reset_ids(cls) -> None:
        """Tests only."""
        Entity._counters.clear()

    def to_dict(self) -> dict:
        """Owner of the subclass implements this (used by the JSON repository)."""
        raise NotImplementedError(f"{type(self).__name__}.to_dict not implemented yet")

    @classmethod
    def from_dict(cls, data: dict):
        raise NotImplementedError(f"{cls.__name__}.from_dict not implemented yet")

    def __eq__(self, other: object) -> bool:
        return (isinstance(other, Entity)
                and self._scope() == other._scope() and self._id == other._id)

    def __hash__(self) -> int:
        return hash((self._scope(), self._id))

    def __repr__(self) -> str:
        return f"<{type(self).__name__} #{self._id}>"
