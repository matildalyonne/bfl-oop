"""OWNER #3 - TRIPS & DISPATCH.  File: TripScheduler (cross-object rules live HERE, not in Trip).

RULES TO ENFORCE:
  * no vehicle or driver may be in two EN-ROUTE trips at once  [trg_trip_bi]
  * vehicle must be AVAILABLE and roadworthy to be scheduled
  * driver.is_eligible(vehicle.vehicle_type) must be True
  * complete_trip(): after trip.complete(...), credit the driver:
        driver.credit_wage(trip.distance_km * constants.DRIVER_WAGE_PER_KM)
  * EVERY public method that creates/changes a trip publishes an event:
        events.publish(AuditAction.INSERT, "trip", trip.id)
"""
from __future__ import annotations

from datetime import datetime


class TripScheduler:
    def __init__(self, trips: list | None = None) -> None:
        # TODO(#3): keep a private list of trips
        raise NotImplementedError("TODO #3")

    @property
    def trips(self) -> tuple:
        raise NotImplementedError("TODO #3")

    def schedule(self, *, customer, route, vehicle, driver, start_location: str,
                 finish_location: str, cargo_weight_kg: int, start_time: datetime):
        """Validate everything above, build a Trip, store it, publish INSERT, return it."""
        raise NotImplementedError("TODO #3")

    def start_trip(self, trip) -> None:
        raise NotImplementedError("TODO #3")

    def complete_trip(self, trip, finish_time: datetime, odometer_finish: int) -> None:
        raise NotImplementedError("TODO #3")

    def has_conflict(self, vehicle, driver) -> bool:
        raise NotImplementedError("TODO #3")

    def eligible_drivers(self, drivers, vehicle) -> list:
        raise NotImplementedError("TODO #3")

    def available_vehicles(self, vehicles, cargo_weight_kg: int) -> list:
        raise NotImplementedError("TODO #3")

    def trips_for_driver(self, driver) -> list:
        raise NotImplementedError("TODO #3")

    def trips_for_customer(self, customer) -> list:
        raise NotImplementedError("TODO #3")
