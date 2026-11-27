"""Tiny observer bus. Services publish; the audit log (system layer) subscribes.
Modules NEVER import AuditLog - they only call events.publish(...).

    events.publish(AuditAction.INSERT, "trip", trip.id, user_id=None)
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from . import clock
from .enums import AuditAction


@dataclass(frozen=True)
class Event:
    action: AuditAction
    table: str
    record_id: int
    user_id: int | None
    timestamp: datetime


Handler = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[Handler] = []

    def subscribe(self, handler: Handler) -> None:
        if handler not in self._subscribers:
            self._subscribers.append(handler)

    def unsubscribe(self, handler: Handler) -> None:
        if handler in self._subscribers:
            self._subscribers.remove(handler)

    def publish(self, action: AuditAction, table: str, record_id: int,
                user_id: int | None = None) -> Event:
        event = Event(AuditAction.parse(action), table, record_id, user_id, clock.now())
        for handler in list(self._subscribers):
            handler(event)
        return event

    def clear(self) -> None:
        self._subscribers.clear()


events = EventBus()  # the one shared bus
