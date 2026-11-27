"""OWNER #3 - TRIPS & DISPATCH.  File: Trip (the state machine).

MILESTONES you can claim here: 2 (encapsulation, illegal states), 5 (data integrity, no illegal transitions).

STATE MACHINE:  pending --start()--> en route --complete(...)--> completed   (nothing goes backwards)

RULES TO ENFORCE:
  * start_location / finish_location valid ('Place, Area')
  * cargo_weight_kg > 0 and vehicle.can_carry(cargo_weight_kg)
  * start(): only from PENDING; odometer_start = vehicle.odometer; calls vehicle.assign()
  * complete(): only from EN_ROUTE; finish_time > start_time and <= clock.now();
                odometer_finish > odometer_start; calls vehicle.release(odometer_finish)
  * a completed trip can never change again  [trg_trip_bu]
  * status, odometer_*, finish_time are READ-ONLY properties

CONTRACT other modules rely on (keep names):
    trip.status -> TripStatus      trip.customer / .route / .vehicle / .driver
    trip.cargo_weight_kg           trip.distance_km (odometer_finish - odometer_start, only once completed)
    trip.start() / trip.complete(finish_time, odometer_finish)
"""
from __future__ import annotations

from datetime import datetime

from bfl.core.base import Describable, Entity
from bfl.core.enums import TripStatus


class Trip(Entity, Describable):
    _id_scope = "trip"

    def __init__(self, *, customer, route, vehicle, driver, start_location: str,
                 finish_location: str, cargo_weight_kg: int, start_time: datetime,
                 trip_id: int | None = None) -> None:
        super().__init__(trip_id)
        # TODO(#3): validate + store; status starts PENDING
        raise NotImplementedError("TODO #3")

    @property
    def status(self) -> TripStatus:
        raise NotImplementedError("TODO #3")

    def start(self) -> None:
        raise NotImplementedError("TODO #3")

    def complete(self, finish_time: datetime, odometer_finish: int) -> None:
        raise NotImplementedError("TODO #3")

    def describe(self) -> str:
        raise NotImplementedError("TODO #3")
