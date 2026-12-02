"""OWNER #3 - TRIPS & DISPATCH.  File: TripScheduler (cross-object rules live HERE, not in Trip).

RULES TO ENFORCE:
  * no vehicle or driver may be in two EN-ROUTE trips at once  [trg_trip_bi]
  * vehicle must be AVAILABLE and roadworthy to be scheduled
  * driver.is_eligible(vehicle.vehicle_type) must be True
  * complete_trip(): after trip.complete(...), credit the driver:
        driver.credit_wage(trip.distance_km * constants.DRIVER_WAGE_PER_KM)
  * EVERY public method that creates/changes a trip publishes an event:
        events.publish(AuditAction.INSERT, "trip", trip.id)

Design notes
  * schedule() publishes INSERT; start_trip()/complete_trip() change the trip through Trip, which
    publishes the UPDATE itself (so the audit trail is complete even if Trip is used directly,
    and nothing is published twice).
  * Rule failures are IllegalStateError (the state of the world forbids it: vehicle busy, driver
    not eligible, double booking); malformed input is ValidationError.
  * The scheduler only knows trips it created (or was given). start_trip()/complete_trip() refuse
    a trip it does not track, because an untracked trip would bypass the double-booking rule.
"""
from __future__ import annotations

from datetime import datetime

from bfl.core import constants
from bfl.core.enums import AuditAction, TripStatus, VehicleStatus
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.core.validators import require_positive
from bfl.fleet import Vehicle
from bfl.people import Driver

from .route import require_whole_number
from .trip import Trip


class TripScheduler:
    """Schedules, starts and completes trips while enforcing the rules that span several objects."""

    def __init__(self, trips: list | None = None) -> None:
        self._trips: list[Trip] = []
        for trip in trips or []:
            if not isinstance(trip, Trip):
                raise ValidationError(f"TripScheduler can only hold Trip objects, got {trip!r}.")
            self._trips.append(trip)

    @property
    def trips(self) -> tuple:
        """Every trip this scheduler knows (read-only copy)."""
        return tuple(self._trips)

    # --- rules -----------------------------------------------------------------------------
    def has_conflict(self, vehicle, driver) -> bool:
        """True if the vehicle OR the driver is already on an EN_ROUTE trip."""
        return bool(self._en_route_clashes(vehicle, driver))

    def _en_route_clashes(self, vehicle, driver, ignore: Trip | None = None) -> list[Trip]:
        return [t for t in self._trips
                if t.status is TripStatus.EN_ROUTE and t is not ignore
                and (t.vehicle == vehicle or t.driver == driver)]

    def _check_free(self, vehicle, driver, ignore: Trip | None = None) -> None:
        for other in self._en_route_clashes(vehicle, driver, ignore):
            who = (f"Vehicle {vehicle.number_plate}" if other.vehicle == vehicle
                   else f"Driver {driver.full_name}")
            raise IllegalStateError(f"{who} is already on en-route trip #{other.id}.")

    @staticmethod
    def _check_vehicle_ready(vehicle: Vehicle) -> None:
        if vehicle.status is not VehicleStatus.AVAILABLE:
            raise IllegalStateError(
                f"Vehicle {vehicle.number_plate} is not available (it is {vehicle.status.value}).")
        if not vehicle.is_roadworthy():
            raise IllegalStateError(
                f"Vehicle {vehicle.number_plate} is not roadworthy (insurance or maintenance).")

    @staticmethod
    def _check_driver_eligible(driver: Driver, vehicle: Vehicle) -> None:
        if not driver.is_eligible(vehicle.vehicle_type):
            raise IllegalStateError(
                f"Driver {driver.full_name} is not eligible to drive a "
                f"{vehicle.vehicle_type.value} vehicle (licence, distance class, medical or "
                f"traffic violations).")

    def _require_tracked(self, trip) -> None:
        if not isinstance(trip, Trip):
            raise ValidationError(f"Expected a Trip, got {type(trip).__name__}.")
        if not any(t is trip for t in self._trips):
            raise ValidationError(f"Trip #{trip.id} was not scheduled by this scheduler.")

    # --- commands --------------------------------------------------------------------------
    def schedule(self, *, customer, route, vehicle, driver, start_location: str,
                 finish_location: str, cargo_weight_kg: int, start_time: datetime):
        """Validate everything above, build a Trip, store it, publish INSERT, return it."""
        if not isinstance(vehicle, Vehicle):
            raise ValidationError(f"vehicle must be a Vehicle, got {type(vehicle).__name__}.")
        if not isinstance(driver, Driver):
            raise ValidationError(f"driver must be a Driver, got {type(driver).__name__}.")
        self._check_vehicle_ready(vehicle)
        self._check_driver_eligible(driver, vehicle)
        self._check_free(vehicle, driver)
        trip = Trip(customer=customer, route=route, vehicle=vehicle, driver=driver,
                    start_location=start_location, finish_location=finish_location,
                    cargo_weight_kg=cargo_weight_kg, start_time=start_time)
        self._trips.append(trip)
        events.publish(AuditAction.INSERT, "trip", trip.id)
        return trip

    def start_trip(self, trip) -> None:
        """PENDING -> EN_ROUTE, after re-checking driver eligibility and double booking."""
        self._require_tracked(trip)
        if trip.status is TripStatus.PENDING:
            self._check_driver_eligible(trip.driver, trip.vehicle)
            self._check_free(trip.vehicle, trip.driver, ignore=trip)
        trip.start()  # also rejects any trip that is not PENDING; publishes the UPDATE

    def complete_trip(self, trip, finish_time: datetime, odometer_finish: int) -> None:
        """EN_ROUTE -> COMPLETED, then credit the driver's wage for the kilometres driven."""
        self._require_tracked(trip)
        require_whole_number(odometer_finish, "finish odometer")
        trip.complete(finish_time, odometer_finish)  # publishes the UPDATE
        trip.driver.credit_wage(trip.distance_km * constants.DRIVER_WAGE_PER_KM)

    # --- queries ---------------------------------------------------------------------------
    def eligible_drivers(self, drivers, vehicle) -> list:
        """The drivers who may drive this vehicle's type."""
        return [d for d in drivers if d.is_eligible(vehicle.vehicle_type)]

    def available_vehicles(self, vehicles, cargo_weight_kg: int) -> list:
        """Vehicles that could be scheduled now: AVAILABLE, roadworthy and big enough."""
        require_positive(require_whole_number(cargo_weight_kg, "cargo weight"), "cargo weight")
        return [v for v in vehicles
                if v.status is VehicleStatus.AVAILABLE and v.is_roadworthy()
                and v.can_carry(cargo_weight_kg)]

    def trips_for_driver(self, driver) -> list:
        """Every trip (any status) driven by this driver."""
        return [t for t in self._trips if t.driver == driver]

    def trips_for_customer(self, customer) -> list:
        """Every trip (any status) booked by this customer."""
        return [t for t in self._trips if t.customer == customer]