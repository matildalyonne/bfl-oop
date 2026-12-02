"""OWNER #4 - LOGS.  File: MaintenanceScheduler (cross-vehicle maintenance rules).

  * start_service(vehicle): vehicle.send_to_maintenance(); publish UPDATE event
  * complete_service(vehicle, log): store log, vehicle.return_from_maintenance()
  * overdue(vehicles) / due_soon(vehicles, days) mirror v_mech_due_soon (constants.MAINTENANCE_DUE_SOON_DAYS)
  * next_due_after(vehicle, odometer, on_date): uses vehicle.service_interval_km() (POLYMORPHIC call)
  * history(vehicle), total_cost(vehicle) mirror v_mech_vehicle_history / v_fin_maintenance_costs
  * publish INSERT/UPDATE events via bfl.core.events
"""
from __future__ import annotations

from datetime import date, timedelta

from bfl.core import clock, constants
from bfl.core.enums import AuditAction
from bfl.core.events import events
from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_date, require_non_negative, require_positive
from bfl.fleet import Vehicle

from .maintenance_log import MaintenanceLog


class MaintenanceScheduler:
    def __init__(self, logs: list | None = None) -> None:
        self._logs: list[MaintenanceLog] = []
        for log in logs or []:
            if not isinstance(log, MaintenanceLog):
                raise ValidationError(
                    f"MaintenanceScheduler can only hold MaintenanceLog objects, "
                    f"got {log!r}."
                )
            self._logs.append(log)

    @property
    def logs(self) -> tuple:
        return tuple(self._logs)

    def start_service(self, vehicle) -> None:
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(
                f"vehicle must be a Vehicle, got {type(vehicle).__name__}."
            )
        vehicle.send_to_maintenance()

    def complete_service(self, vehicle, log) -> None:
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(
                f"vehicle must be a Vehicle, got {type(vehicle).__name__}."
            )
        if not isinstance(log, MaintenanceLog):
            raise ValidationError(
                f"log must be a MaintenanceLog, got {type(log).__name__}."
            )
        if log.vehicle is not vehicle:
            raise ValidationError("Maintenance log must belong to the scheduled vehicle.")

        vehicle.return_from_maintenance()
        if not any(existing is log for existing in self._logs):
            self._logs.append(log)
        events.publish(AuditAction.INSERT, "maintenance_log", log.id)

    def overdue(self, vehicles, on_date: date | None = None) -> list:
        on_date = require_date(on_date or clock.today(), "date")
        return [
            vehicle
            for vehicle in vehicles
            if isinstance(vehicle, Vehicle)
            and vehicle.next_maintenance_due is not None
            and vehicle.next_maintenance_due < on_date
        ]

    def due_soon(self, vehicles, days: int | None = None, on_date: date | None = None) -> list:
        on_date = require_date(on_date or clock.today(), "date")
        if days is None:
            days = constants.MAINTENANCE_DUE_SOON_DAYS
        if isinstance(days, bool) or not isinstance(days, int):
            raise ValidationError("days must be a whole number.")
        days = require_non_negative(days, "days")
        end_date = on_date + timedelta(days=days)
        return [
            vehicle
            for vehicle in vehicles
            if isinstance(vehicle, Vehicle)
            and vehicle.next_maintenance_due is not None
            and on_date <= vehicle.next_maintenance_due <= end_date
        ]

    def next_due_after(self, vehicle, odometer: int, on_date: date | None = None) -> date:
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(
                f"vehicle must be a Vehicle, got {type(vehicle).__name__}."
            )
        if isinstance(odometer, bool) or not isinstance(odometer, int):
            raise ValidationError("odometer must be a whole number.")
        odometer = require_non_negative(odometer, "odometer")
        on_date = require_date(on_date or clock.today(), "date")

        interval_km = vehicle.service_interval_km()
        if isinstance(interval_km, bool) or not isinstance(interval_km, int):
            raise ValidationError("service interval must be a whole number.")
        interval_km = require_positive(interval_km, "service interval")

        return on_date + timedelta(days=max(1, interval_km // 100))

    def history(self, vehicle) -> list:
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(
                f"vehicle must be a Vehicle, got {type(vehicle).__name__}."
            )
        return [
            log
            for log in self._logs
            if log.vehicle is vehicle
        ]

    def total_cost(self, vehicle) -> int:
        return sum(log.cost() for log in self.history(vehicle))
