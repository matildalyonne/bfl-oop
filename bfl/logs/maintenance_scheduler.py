"""OWNER #4 - LOGS.  File: MaintenanceScheduler (cross-vehicle maintenance rules).

  * start_service(vehicle): vehicle.send_to_maintenance(); publish UPDATE event
  * complete_service(vehicle, log): store log, vehicle.return_from_maintenance()
  * overdue(vehicles) / due_soon(vehicles, days) mirror v_mech_due_soon (constants.MAINTENANCE_DUE_SOON_DAYS)
  * next_due_after(vehicle, odometer, on_date): uses vehicle.service_interval_km() (POLYMORPHIC call)
  * history(vehicle), total_cost(vehicle) mirror v_mech_vehicle_history / v_fin_maintenance_costs
  * publish INSERT/UPDATE events via bfl.core.events
"""
from __future__ import annotations

from datetime import date


class MaintenanceScheduler:
    def __init__(self, logs: list | None = None) -> None:
        raise NotImplementedError("TODO #4")

    def start_service(self, vehicle) -> None:
        raise NotImplementedError("TODO #4")

    def complete_service(self, vehicle, log) -> None:
        raise NotImplementedError("TODO #4")

    def overdue(self, vehicles, on_date: date | None = None) -> list:
        raise NotImplementedError("TODO #4")

    def due_soon(self, vehicles, days: int | None = None, on_date: date | None = None) -> list:
        raise NotImplementedError("TODO #4")

    def next_due_after(self, vehicle, odometer: int, on_date: date | None = None) -> date:
        raise NotImplementedError("TODO #4")

    def history(self, vehicle) -> list:
        raise NotImplementedError("TODO #4")

    def total_cost(self, vehicle) -> int:
        raise NotImplementedError("TODO #4")
