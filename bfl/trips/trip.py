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

Design notes
  * Exceptions follow the agreed rule: bad DATA -> ValidationError, bad TRANSITION -> IllegalStateError.
  * Every failing call leaves the trip (and the vehicle) exactly as it was: the vehicle is changed
    first, the trip only afterwards, so a refusal from the vehicle cannot leave a half-moved trip.
  * Rules that need other trips (double booking, driver eligibility, wages) live in TripScheduler.
  * distance_km is None until the trip is completed (the same goes for odometer_finish/finish_time).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime

from bfl.core import clock
from bfl.core.base import Describable, Entity
from bfl.core.enums import AuditAction, TripStatus
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.core.validators import (
    require_enum,
    require_location,
    require_non_negative,
    require_positive,
)
from bfl.customers import Customer
from bfl.fleet import Vehicle
from bfl.people import Driver

from .route import Route, require_whole_number


def _require_datetime(value, field: str) -> datetime:
    """A naive ``datetime`` (the project clock is naive); anything else is a ValidationError."""
    if not isinstance(value, datetime):
        raise ValidationError(f"{field} must be a date and time.")
    if value.tzinfo is not None:
        raise ValidationError(f"{field} must not carry a timezone (use bfl.core.clock times).")
    return value


def _require_instance(value, expected: type, field: str):
    if not isinstance(value, expected):
        raise ValidationError(f"{field} must be a {expected.__name__}, got {type(value).__name__}.")
    return value


def _check_cargo(vehicle: Vehicle, weight) -> int:
    """cargo_weight_kg > 0, whole kg, and within the vehicle's maximum weight."""
    weight = require_positive(require_whole_number(weight, "cargo weight"), "cargo weight")
    if not vehicle.can_carry(weight):
        raise ValidationError(
            f"Cargo of {weight} kg exceeds the vehicle's maximum weight "
            f"of {vehicle.max_weight} kg.")
    return weight


def _lookup(pool, entity_id, label: str):
    """Find an entity by id in a mapping {id: obj} or in any iterable of entities."""
    items = pool.values() if isinstance(pool, Mapping) else pool
    for item in items:
        if item.id == entity_id:
            return item
    raise ValidationError(f"Trip data refers to an unknown {label} (id {entity_id!r}).")


def _parse_datetime(value, field: str) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be an ISO date-time string.")
    try:
        return _require_datetime(datetime.fromisoformat(value), field)
    except ValueError:
        raise ValidationError(f"{field} is not a valid ISO date-time: {value!r}.") from None


class Trip(Entity, Describable):
    """One booked journey: a customer's cargo on a route, carried by a vehicle and a driver."""

    _id_scope = "trip"

    def __init__(self, *, customer, route, vehicle, driver, start_location: str,
                 finish_location: str, cargo_weight_kg: int, start_time: datetime,
                 trip_id: int | None = None) -> None:
        # Validate everything first so a bad trip never consumes an auto-increment id.
        _require_instance(customer, Customer, "customer")
        _require_instance(route, Route, "route")
        _require_instance(vehicle, Vehicle, "vehicle")
        _require_instance(driver, Driver, "driver")
        start_location = require_location(start_location, "start location")
        finish_location = require_location(finish_location, "finish location")
        cargo_weight_kg = _check_cargo(vehicle, cargo_weight_kg)
        start_time = _require_datetime(start_time, "start time")
        if trip_id is not None:
            require_positive(require_whole_number(trip_id, "trip id"), "trip id")
        super().__init__(trip_id)
        self._customer = customer
        self._route = route
        self._vehicle = vehicle
        self._driver = driver
        self._start_location = start_location
        self._finish_location = finish_location
        self._cargo_weight_kg = cargo_weight_kg
        self._start_time = start_time
        self._status = TripStatus.PENDING
        self._odometer_start: int | None = None
        self._odometer_finish: int | None = None
        self._finish_time: datetime | None = None

    # --- read-only properties --------------------------------------------------------------
    @property
    def customer(self) -> Customer:
        """The customer who booked the trip."""
        return self._customer

    @property
    def route(self) -> Route:
        """The route the trip follows."""
        return self._route

    @property
    def vehicle(self) -> Vehicle:
        """The vehicle carrying the cargo."""
        return self._vehicle

    @property
    def driver(self) -> Driver:
        """The driver at the wheel."""
        return self._driver

    @property
    def start_time(self) -> datetime:
        """Planned start of the trip."""
        return self._start_time

    @property
    def status(self) -> TripStatus:
        """PENDING -> EN_ROUTE -> COMPLETED. Changed only by start() and complete()."""
        return self._status

    @property
    def odometer_start(self) -> int | None:
        """Vehicle odometer when the trip started (None while PENDING)."""
        return self._odometer_start

    @property
    def odometer_finish(self) -> int | None:
        """Vehicle odometer when the trip completed (None until COMPLETED)."""
        return self._odometer_finish

    @property
    def finish_time(self) -> datetime | None:
        """When the trip completed (None until COMPLETED)."""
        return self._finish_time

    @property
    def distance_km(self) -> int | None:
        """Kilometres driven (finish - start odometer); None until the trip is completed."""
        if self._status is not TripStatus.COMPLETED:
            return None
        return self._odometer_finish - self._odometer_start

    # --- editable booking details (blocked once completed  [trg_trip_bu]) -------------------
    @property
    def start_location(self) -> str:
        """Pick-up place, 'Place, Area'."""
        return self._start_location

    @start_location.setter
    def start_location(self, value: str) -> None:
        self._require_not_completed()
        self._start_location = require_location(value, "start location")
        self._changed()

    @property
    def finish_location(self) -> str:
        """Drop-off place, 'Place, Area'."""
        return self._finish_location

    @finish_location.setter
    def finish_location(self, value: str) -> None:
        self._require_not_completed()
        self._finish_location = require_location(value, "finish location")
        self._changed()

    @property
    def cargo_weight_kg(self) -> int:
        """Cargo weight in whole kg (> 0 and within the vehicle's maximum weight)."""
        return self._cargo_weight_kg

    @cargo_weight_kg.setter
    def cargo_weight_kg(self, value: int) -> None:
        self._require_not_completed()
        self._cargo_weight_kg = _check_cargo(self._vehicle, value)
        self._changed()

    # --- state machine ---------------------------------------------------------------------
    def start(self) -> None:
        """PENDING -> EN_ROUTE. Records the vehicle's odometer and puts the vehicle IN_USE."""
        if self._status is not TripStatus.PENDING:
            raise IllegalStateError(
                f"Only a pending trip can be started (trip #{self.id} is {self._status.value}).")
        odometer = require_whole_number(self._vehicle.odometer, "vehicle odometer")
        self._vehicle.assign()  # raises IllegalStateError if unavailable / not roadworthy
        self._odometer_start = odometer
        self._status = TripStatus.EN_ROUTE
        self._changed()

    def complete(self, finish_time: datetime, odometer_finish: int) -> None:
        """EN_ROUTE -> COMPLETED. Releases the vehicle with its new odometer reading."""
        if self._status is not TripStatus.EN_ROUTE:
            raise IllegalStateError(
                f"Only an en-route trip can be completed "
                f"(trip #{self.id} is {self._status.value}).")
        finish_time = _require_datetime(finish_time, "finish time")
        if finish_time <= self._start_time:
            raise ValidationError("Finish time must be after the start time.")
        if finish_time > clock.now():
            raise ValidationError("Finish time cannot be in the future.")
        odometer_finish = require_whole_number(odometer_finish, "finish odometer")
        require_non_negative(odometer_finish, "finish odometer")
        if odometer_finish <= self._odometer_start:
            raise ValidationError(
                f"Finish odometer ({odometer_finish}) must be greater than the start odometer "
                f"({self._odometer_start}).")
        self._vehicle.release(odometer_finish)  # nothing on the trip has changed yet
        self._finish_time = finish_time
        self._odometer_finish = odometer_finish
        self._status = TripStatus.COMPLETED
        self._changed()

    def _require_not_completed(self) -> None:
        if self._status is TripStatus.COMPLETED:
            raise IllegalStateError(f"Trip #{self.id} is completed and can no longer change.")

    def _changed(self) -> None:
        events.publish(AuditAction.UPDATE, "trip", self.id)

    # --- description + persistence ---------------------------------------------------------
    def describe(self) -> str:
        """One-line description of the trip."""
        return (f"Trip #{self.id} ({self._status.value}): {self._start_location} to "
                f"{self._finish_location} on {self._route.name}, {self._cargo_weight_kg} kg, "
                f"vehicle {self._vehicle.number_plate}, driver {self._driver.full_name}")

    def to_dict(self) -> dict:
        """Plain-data form used by the JSON repository (other objects are stored as ids)."""
        return {
            "id": self.id,
            "customer_id": self._customer.id,
            "route_id": self._route.id,
            "vehicle_id": self._vehicle.id,
            "driver_id": self._driver.id,
            "start_location": self._start_location,
            "finish_location": self._finish_location,
            "cargo_weight_kg": self._cargo_weight_kg,
            "start_time": self._start_time.isoformat(),
            "status": self._status.value,
            "odometer_start": self._odometer_start,
            "odometer_finish": self._odometer_finish,
            "finish_time": self._finish_time.isoformat() if self._finish_time else None,
        }

    @classmethod
    def from_dict(cls, data: dict, *, customers: Iterable | Mapping = (),
                  routes: Iterable | Mapping = (), vehicles: Iterable | Mapping = (),
                  drivers: Iterable | Mapping = ()) -> Trip:
        """Rebuild a trip, resolving the stored ids against the objects already loaded.

        ``customers`` / ``routes`` / ``vehicles`` / ``drivers`` are iterables of the loaded objects
        (or ``{id: object}`` mappings). Load the vehicles in the state they were saved in: a trip
        that was EN_ROUTE is restored as EN_ROUTE without calling vehicle.assign() again.
        Validation runs again, so a corrupt or inconsistent file cannot load.
        """
        try:
            start_time = _parse_datetime(data["start_time"], "start time")
            status = require_enum(data["status"], TripStatus, "status")
            odometer_start = data.get("odometer_start")
            odometer_finish = data.get("odometer_finish")
            finish_time = _parse_datetime(data.get("finish_time"), "finish time")
            customer = _lookup(customers, data["customer_id"], "customer")
            route = _lookup(routes, data["route_id"], "route")
            vehicle = _lookup(vehicles, data["vehicle_id"], "vehicle")
            driver = _lookup(drivers, data["driver_id"], "driver")
            start_location = data["start_location"]
            finish_location = data["finish_location"]
            cargo_weight_kg = data["cargo_weight_kg"]
        except KeyError as exc:
            raise ValidationError(f"Missing field in trip data: {exc}") from None
        cls._check_progress(status, start_time, odometer_start, odometer_finish, finish_time)
        trip = cls(customer=customer, route=route, vehicle=vehicle, driver=driver,
                   start_location=start_location, finish_location=finish_location,
                   cargo_weight_kg=cargo_weight_kg, start_time=start_time,
                   trip_id=data.get("id"))
        trip._status = status
        trip._odometer_start = odometer_start
        trip._odometer_finish = odometer_finish
        trip._finish_time = finish_time
        return trip

    @staticmethod
    def _check_progress(status: TripStatus, start_time: datetime, odometer_start,
                        odometer_finish, finish_time) -> None:
        """The saved progress fields must agree with the saved status."""
        if status is TripStatus.PENDING:
            if (odometer_start, odometer_finish, finish_time) != (None, None, None):
                raise ValidationError("A pending trip cannot have odometer or finish data.")
            return
        require_non_negative(require_whole_number(odometer_start, "start odometer"),
                             "start odometer")
        if status is TripStatus.EN_ROUTE:
            if odometer_finish is not None or finish_time is not None:
                raise ValidationError("An en-route trip cannot have finish data.")
            return
        require_whole_number(odometer_finish, "finish odometer")
        if finish_time is None:
            raise ValidationError("A completed trip needs a finish time.")
        if odometer_finish <= odometer_start:
            raise ValidationError("Finish odometer must be greater than the start odometer.")
        if finish_time <= start_time:
            raise ValidationError("Finish time must be after the start time.")
        if finish_time > clock.now():
            raise ValidationError("Finish time cannot be in the future.")