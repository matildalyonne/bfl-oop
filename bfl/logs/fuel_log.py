"""OWNER #4 - LOGS.  File: FuelLog.

RULES TO ENFORCE  [trg_fuellog_bi + chk_litres/chk_costPerLitre/chk_totalCost]:
  * litres > 0, cost_per_litre > 0; total_cost is DERIVED (litres * cost_per_litre), never set directly
  * trip.status must be EN_ROUTE
  * driver must be trip.driver
  * litres <= trip.vehicle.fuel_capacity
"""
from __future__ import annotations

from datetime import datetime

from .log import Log


class FuelLog(Log):
    def __init__(self, *, logged_by, trip, driver, litres: int, cost_per_litre: int,
                 timestamp: datetime | None = None, log_id: int | None = None) -> None:
        super().__init__(logged_by=logged_by, timestamp=timestamp, log_id=log_id)
        # TODO(#4): validate + store
        raise NotImplementedError("TODO #4")

    @property
    def total_cost(self) -> int:
        raise NotImplementedError("TODO #4")

    def cost(self) -> int:
        raise NotImplementedError("TODO #4")

    def describe(self) -> str:
        raise NotImplementedError("TODO #4")
