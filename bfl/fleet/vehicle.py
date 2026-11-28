"""Fleet vehicles: shared rules and type-specific behaviour."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from bfl.core.base import Describable, Entity
from bfl.core import clock, validators
from bfl.core.enums import AuditAction, VehicleStatus, VehicleType
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError


class Vehicle(Entity, Describable, ABC):
    """Abstract base class for all fleet vehicles."""

    _id_scope = "vehicle"

    def __init__(
        self,
        *,
        number_plate: str,
        brand: str,
        model: str,
        vin: str,
        year: int,
        color: str,
        max_weight: int,
        fuel_capacity: int,
        odometer: int = 0,
        status: VehicleStatus = VehicleStatus.AVAILABLE,
        vehicle_id: int | None = None,
    ) -> None:
        super().__init__(vehicle_id)

        self._number_plate = validators.require_plate(number_plate)
        self._brand = validators.require_non_empty(brand, "brand")
        self._model = validators.require_non_empty(model, "model")
        self._vin = validators.require_vin(vin)
        self._year = int(validators.require_positive(year, "year"))
        self._color = validators.require_non_empty(color, "color")
        self._max_weight = validators.require_positive(
            max_weight, "maximum weight"
        )
        self._fuel_capacity = validators.require_positive(
            fuel_capacity, "fuel capacity"
        )
        self._odometer = validators.require_non_negative(
            odometer, "odometer"
        )
        self._status = validators.require_enum(
            status, VehicleStatus, "status"
        )

        self._next_maintenance_due: date | None = None
        self._insurances: list = []

    # ABSTRACTION
    @property
    @abstractmethod
    def vehicle_type(self) -> VehicleType:
        """Return the specific type of vehicle."""
        ...

    @abstractmethod
    def service_interval_km(self) -> int:
        """Return the service interval for this vehicle."""
        ...

    @abstractmethod
    def estimated_range_km(self) -> int:
        """Calculate the estimated vehicle range."""
        ...

    # ENCAPSULATION: READ-ONLY PROPERTIES
    @property
    def number_plate(self):
        return self._number_plate

    @property
    def brand(self):
        return self._brand

    @property
    def model(self):
        return self._model

    @property
    def vin(self):
        return self._vin

    @property
    def year(self):
        return self._year

    @property
    def color(self):
        return self._color

    @property
    def status(self):
        return self._status

    @property
    def odometer(self):
        return self._odometer

    @property
    def fuel_capacity(self):
        return self._fuel_capacity

    @property
    def max_weight(self):
        return self._max_weight

    @property
    def next_maintenance_due(self):
        return self._next_maintenance_due

    @property
    def insurances(self):
        return tuple(self._insurances)

    # UPDATE MAINTENANCE DATE
    def set_next_maintenance_due(self, due: date) -> None:
        self._next_maintenance_due = validators.require_date(
            due, "maintenance due date"
        )
        events.publish(AuditAction.UPDATE, "vehicle", self.id)

    # COMPOSITION: VEHICLE HAS INSURANCE
    def add_insurance(self, policy) -> None:
        if policy.vehicle is not self:
            raise ValueError("Policy must belong to this vehicle.")

        if policy not in self._insurances:
            self._insurances.append(policy)

    def has_valid_insurance(self, on_date: date | None = None) -> bool:
        on_date = validators.require_date(
            on_date or clock.today(), "date"
        )
        return any(
            policy.is_valid_on(on_date)
            for policy in self._insurances
        )

    # ROADWORTHINESS
    def is_roadworthy(self, on_date: date | None = None) -> bool:
        on_date = validators.require_date(
            on_date or clock.today(), "date"
        )

        insurance_valid = self.has_valid_insurance(on_date)

        maintenance_valid = (
            self._next_maintenance_due is None
            or self._next_maintenance_due >= on_date
        )

        return insurance_valid and maintenance_valid

    # CARGO VALIDATION
    def can_carry(self, weight_kg: int) -> bool:
        validators.require_non_negative(weight_kg, "cargo weight")
        return weight_kg <= self._max_weight

    # STATE MANAGEMENT
    def assign(self) -> None:
        if self._status is not VehicleStatus.AVAILABLE:
            raise IllegalStateError(
                "Only an available vehicle can be assigned."
            )

        if not self.is_roadworthy():
            raise IllegalStateError(
                "Vehicle is not roadworthy (insurance or maintenance)."
            )

        self._status = VehicleStatus.IN_USE
        events.publish(AuditAction.UPDATE, "vehicle", self.id)

    def release(self, odometer_finish: int) -> None:
        if self._status is not VehicleStatus.IN_USE:
            raise IllegalStateError(
                "Only a vehicle in use can be released."
            )

        validators.require_non_negative(
            odometer_finish, "odometer"
        )

        if odometer_finish < self._odometer:
            raise IllegalStateError("Odometer cannot decrease.")

        self._odometer = odometer_finish
        self._status = VehicleStatus.AVAILABLE

        events.publish(AuditAction.UPDATE, "vehicle", self.id)

    def send_to_maintenance(self) -> None:
        if self._status not in (
            VehicleStatus.AVAILABLE,
            VehicleStatus.IN_USE,
        ):
            raise IllegalStateError(
                "Vehicle cannot enter maintenance from this status."
            )

        self._status = VehicleStatus.UNDER_MAINTENANCE
        events.publish(AuditAction.UPDATE, "vehicle", self.id)

    def return_from_maintenance(self) -> None:
        if self._status is not VehicleStatus.UNDER_MAINTENANCE:
            raise IllegalStateError(
                "Vehicle is not under maintenance."
            )

        if not self.is_roadworthy():
            raise IllegalStateError(
                "Vehicle must be roadworthy before returning."
            )

        self._status = VehicleStatus.AVAILABLE
        events.publish(AuditAction.UPDATE, "vehicle", self.id)


# INHERITANCE
class LongDistanceTruck(Vehicle):

    @property
    def vehicle_type(self):
        return VehicleType.LONG_DISTANCE

    def service_interval_km(self):
        return 10000

    def estimated_range_km(self):
        return int(self.fuel_capacity * 3)

    def describe(self):
        return (
            f"Long-distance truck {self.number_plate} "
            f"({self.brand} {self.model})"
        )


class ShortDistanceTruck(Vehicle):

    @property
    def vehicle_type(self):
        return VehicleType.SHORT_DISTANCE

    def service_interval_km(self):
        return 7500

    def estimated_range_km(self):
        return int(self.fuel_capacity * 5)

    def describe(self):
        return (
            f"Short-distance truck {self.number_plate} "
            f"({self.brand} {self.model})"
        )


class TriCycle(Vehicle):

    @property
    def vehicle_type(self):
        return VehicleType.TRI_CYCLE

    def service_interval_km(self):
        return 5000

    def estimated_range_km(self):
        return int(self.fuel_capacity * 25)

    def describe(self):
        return (
            f"Tri-cycle {self.number_plate} "
            f"({self.brand} {self.model})"
        )