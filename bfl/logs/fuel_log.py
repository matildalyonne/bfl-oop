"""OWNER #4 - LOGS.  File: FuelLog.

RULES TO ENFORCE  [trg_fuellog_bi + chk_litres/chk_costPerLitre/chk_totalCost]:
  * litres > 0, cost_per_litre > 0; total_cost is DERIVED (litres * cost_per_litre), never set directly
  * trip.status must be EN_ROUTE
  * driver must be trip.driver
  * litres <= trip.vehicle.fuel_capacity
"""
from __future__ import annotations

from datetime import datetime

from bfl.core.enums import TripStatus
from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_positive
from bfl.people import Driver
from bfl.trips import Trip
from bfl.trips.route import require_whole_number

from .log import Log


class FuelLog(Log):
    def __init__(self, *, logged_by, trip, driver, litres: int, cost_per_litre: int,
                 timestamp: datetime | None = None, log_id: int | None = None) -> None:
        super().__init__(logged_by=logged_by, timestamp=timestamp, log_id=log_id)
        if not isinstance(trip, Trip):
            raise ValidationError(
                f"trip must be a Trip, got {type(trip).__name__}."
            )
        if not isinstance(driver, Driver):
            raise ValidationError(
                f"driver must be a Driver, got {type(driver).__name__}."
            )
        if trip.status is not TripStatus.EN_ROUTE:
            raise ValidationError("Fuel can only be logged for an en-route trip.")
        if driver is not trip.driver:
            raise ValidationError("The fuel log driver must match the trip driver.")

        litres = require_whole_number(litres, "litres")
        litres = require_positive(litres, "litres")
        cost_per_litre = require_whole_number(cost_per_litre, "cost per litre")
        cost_per_litre = require_positive(cost_per_litre, "cost per litre")
        if litres > trip.vehicle.fuel_capacity:
            raise ValidationError(
                f"Litres ({litres}) cannot exceed vehicle fuel capacity "
                f"({trip.vehicle.fuel_capacity})."
            )

        self._trip = trip
        self._driver = driver
        self._litres = litres
        self._cost_per_litre = cost_per_litre

    @property
    def trip(self) -> Trip:
        return self._trip

    @property
    def driver(self) -> Driver:
        return self._driver

    @property
    def litres(self) -> int:
        return self._litres

    @property
    def cost_per_litre(self) -> int:
        return self._cost_per_litre

    @property
    def total_cost(self) -> int:
        return self._litres * self._cost_per_litre

    def cost(self) -> int:
        return self.total_cost

    def describe(self) -> str:
        return (
            f"Fuel {self._litres} L for trip #{self._trip.id}; "
            f"cost UGX {self.total_cost:,}."
        )
