"""OWNER #4 - LOGS.  File: MaintenanceLog.

RULES TO ENFORCE  [chk_odometer, cost]:
  * odometer >= 0 and >= vehicle.odometer is NOT required (assumption - decide), cost_amount >= 0
  * service_type non-empty; next_due_date after the log's date
  * mechanic must be a Mechanic instance (people.non_driving.Mechanic)
  * on creation call vehicle.set_next_maintenance_due(next_due_date)
"""
from __future__ import annotations

from datetime import date, datetime

from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_date, require_non_empty, require_non_negative
from bfl.fleet import Vehicle
from bfl.people import Mechanic
from bfl.trips.route import require_whole_number

from .log import Log


class MaintenanceLog(Log):
    def __init__(self, *, logged_by, vehicle, mechanic, odometer: int, service_type: str,
                 cost_amount: int, next_due_date: date, driver=None,
                 timestamp: datetime | None = None, log_id: int | None = None) -> None:
        super().__init__(logged_by=logged_by, timestamp=timestamp, log_id=log_id)
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(
                f"vehicle must be a Vehicle, got {type(vehicle).__name__}."
            )
        if not isinstance(mechanic, Mechanic):
            raise ValidationError(
                f"mechanic must be a Mechanic, got {type(mechanic).__name__}."
            )

        odometer = require_whole_number(odometer, "odometer")
        odometer = require_non_negative(odometer, "odometer")
        service_type = require_non_empty(service_type, "service type")
        cost_amount = require_whole_number(cost_amount, "cost amount")
        cost_amount = require_non_negative(cost_amount, "cost amount")
        next_due_date = require_date(next_due_date, "next due date")

        log_date = self.timestamp.date()
        if next_due_date <= log_date:
            raise ValidationError("Next due date must be after the log date.")

        self._vehicle = vehicle
        self._mechanic = mechanic
        self._odometer = odometer
        self._service_type = service_type
        self._cost_amount = cost_amount
        self._next_due_date = next_due_date
        self._driver = driver

        vehicle.set_next_maintenance_due(next_due_date)

    @property
    def vehicle(self) -> Vehicle:
        return self._vehicle

    @property
    def mechanic(self) -> Mechanic:
        return self._mechanic

    @property
    def odometer(self) -> int:
        return self._odometer

    @property
    def service_type(self) -> str:
        return self._service_type

    @property
    def cost_amount(self) -> int:
        return self._cost_amount

    @property
    def next_due_date(self) -> date:
        return self._next_due_date

    @property
    def driver(self):
        return self._driver

    def cost(self) -> int:
        return self._cost_amount

    def describe(self) -> str:
        return (
            f"{self._service_type} maintenance for {self._vehicle.number_plate} "
            f"at {self._odometer} km; cost UGX {self._cost_amount:,}; "
            f"next due {self._next_due_date.isoformat()}."
        )
