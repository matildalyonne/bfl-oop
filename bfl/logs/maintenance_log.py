"""OWNER #4 - LOGS.  File: MaintenanceLog.

RULES TO ENFORCE  [chk_odometer, cost]:
  * odometer >= 0 and >= vehicle.odometer is NOT required (assumption - decide), cost_amount >= 0
  * service_type non-empty; next_due_date after the log's date
  * mechanic must be a Mechanic instance (people.non_driving.Mechanic)
  * on creation call vehicle.set_next_maintenance_due(next_due_date)
"""
from __future__ import annotations

from datetime import date, datetime

from .log import Log


class MaintenanceLog(Log):
    def __init__(self, *, logged_by, vehicle, mechanic, odometer: int, service_type: str,
                 cost_amount: int, next_due_date: date, driver=None,
                 timestamp: datetime | None = None, log_id: int | None = None) -> None:
        super().__init__(logged_by=logged_by, timestamp=timestamp, log_id=log_id)
        # TODO(#4): validate + store
        raise NotImplementedError("TODO #4")

    def cost(self) -> int:
        raise NotImplementedError("TODO #4")

    def describe(self) -> str:
        raise NotImplementedError("TODO #4")
