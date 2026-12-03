"""Append-only audit trail observing the shared domain event bus."""
from dataclasses import dataclass
from datetime import datetime
from bfl.core.enums import AuditAction
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError

@dataclass(frozen=True)
class AuditEntry:
    audit_id: int
    action: AuditAction
    table: str
    record_id: int
    user_id: int | None
    timestamp: datetime

class AuditLog:
    def __init__(self):
        self._entries = []
        self._next_id = 1
        self._bus = None
    def attach(self, bus=None):
        bus = bus or events
        if self._bus is bus:
            return
        if self._bus is not None:
            self._bus.unsubscribe(self._record)
        self._bus = bus
        bus.subscribe(self._record)
    def _record(self, event):
        self._entries.append(AuditEntry(self._next_id, event.action, event.table,
                                        event.record_id, event.user_id, event.timestamp))
        self._next_id += 1
    def entries(self): return tuple(self._entries)
    def by_table(self, table): return [e for e in self._entries if e.table == table]
    def by_user(self, user_id): return [e for e in self._entries if e.user_id == user_id]
    def deletions(self): return [e for e in self._entries if e.action is AuditAction.DELETE]
    def update(self, *args, **kwargs): raise IllegalStateError("Audit entries are immutable; updates are forbidden.")
    def delete(self, *args, **kwargs): raise IllegalStateError("Audit entries are append-only; deletion is forbidden.")
