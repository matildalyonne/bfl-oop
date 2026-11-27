"""OWNER #6 - SYSTEM LAYER.  File: AuditEntry + AuditLog (append-only).

RULES TO ENFORCE  [trg_audit_log_bu / trg_audit_log_bd]:
  * AuditEntry is IMMUTABLE (frozen dataclass): audit_id, action, table, record_id, user_id, timestamp
  * AuditLog subscribes to bfl.core.events.events via attach(); it builds an entry per Event
  * AuditLog has NO way to edit or remove an entry: update() / delete() exist ONLY to raise IllegalStateError
    (so the presentation can demonstrate it)
  * entries() returns a TUPLE copy; helpers: by_table(), by_user(), deletions()  (mirror the v_audit_* views)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from bfl.core.enums import AuditAction


@dataclass(frozen=True)
class AuditEntry:
    audit_id: int
    action: AuditAction
    table: str
    record_id: int
    user_id: int | None
    timestamp: datetime


class AuditLog:
    def __init__(self) -> None:
        raise NotImplementedError("TODO #6")

    def attach(self, bus=None) -> None:
        """Subscribe to the event bus (default: bfl.core.events.events)."""
        raise NotImplementedError("TODO #6")

    def entries(self) -> tuple: raise NotImplementedError("TODO #6")
    def by_table(self, table: str) -> list: raise NotImplementedError("TODO #6")
    def by_user(self, user_id: int) -> list: raise NotImplementedError("TODO #6")
    def deletions(self) -> list: raise NotImplementedError("TODO #6")
    def update(self, *args, **kwargs): raise NotImplementedError("TODO #6 -> raise IllegalStateError")
    def delete(self, *args, **kwargs): raise NotImplementedError("TODO #6 -> raise IllegalStateError")
