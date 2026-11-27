"""OWNER #2 - FLEET.  File: Vehicle hierarchy.

MILESTONES you can claim here: 2 (encapsulation, state machine), 3 (inheritance), 4 (polymorphism).

RULES TO ENFORCE:
  * number_plate (upper-cased, AB123CD), vin (upper-cased) via validators; max_weight > 0; fuel_capacity > 0
  * odometer >= 0 and can only INCREASE (no free setter)
  * STATUS STATE MACHINE (status is read-only; change it only through the methods below):
        available --assign()--> in use --release(odometer)--> available
        available/in use --send_to_maintenance()--> under maintenance --return_from_maintenance()--> available
  * assign() and return_from_maintenance() require is_roadworthy():
        valid insurance today AND next_maintenance_due not in the past   [trg_vehicle_bu]
  * illegal transitions raise IllegalStateError

CONTRACT other modules rely on (keep names/signatures):
    vehicle.vehicle_type -> VehicleType          vehicle.status / .odometer / .fuel_capacity / .max_weight
    vehicle.assign() / .release(odometer_finish) / .send_to_maintenance() / .return_from_maintenance()
    vehicle.is_roadworthy(on_date=None) -> bool  vehicle.can_carry(weight_kg) -> bool
    vehicle.set_next_maintenance_due(d: date)    <- called by MaintenanceLog (owner #4)
    vehicle.service_interval_km() -> int         <- polymorphic, used by MaintenanceScheduler
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from bfl.core.base import Describable, Entity
from bfl.core.enums import VehicleStatus, VehicleType


class Vehicle(Entity, Describable, ABC):
    _id_scope = "vehicle"

    def __init__(self, *, number_plate: str, brand: str, model: str, vin: str, year: int,
                 color: str, max_weight: int, fuel_capacity: int, odometer: int = 0,
                 status: VehicleStatus = VehicleStatus.AVAILABLE,
                 vehicle_id: int | None = None) -> None:
        super().__init__(vehicle_id)
        # TODO(#2): validate + store (private attributes)
        raise NotImplementedError("TODO #2")

    # --- abstract = what each subclass MUST provide (polymorphism) ---
    @property
    @abstractmethod
    def vehicle_type(self) -> VehicleType: ...

    @abstractmethod
    def service_interval_km(self) -> int:
        """km between services (long > short > tri-cycle)."""

    @abstractmethod
    def estimated_range_km(self) -> int:
        """fuel_capacity x this type's km-per-litre."""

    # --- concrete, shared by all subclasses (code reuse) ---
    # TODO(#2): read-only properties: number_plate, vin, status, odometer, fuel_capacity, max_weight,
    #           next_maintenance_due, insurances (return a tuple copy)

    def set_next_maintenance_due(self, due: date) -> None:
        raise NotImplementedError("TODO #2")

    def add_insurance(self, policy) -> None:
        """policy is an Insurance whose .vehicle must be self."""
        raise NotImplementedError("TODO #2")

    def has_valid_insurance(self, on_date: date | None = None) -> bool:
        raise NotImplementedError("TODO #2")

    def is_roadworthy(self, on_date: date | None = None) -> bool:
        raise NotImplementedError("TODO #2")

    def can_carry(self, weight_kg: int) -> bool:
        raise NotImplementedError("TODO #2")

    def assign(self) -> None:
        raise NotImplementedError("TODO #2")

    def release(self, odometer_finish: int) -> None:
        raise NotImplementedError("TODO #2")

    def send_to_maintenance(self) -> None:
        raise NotImplementedError("TODO #2")

    def return_from_maintenance(self) -> None:
        raise NotImplementedError("TODO #2")


class LongDistanceTruck(Vehicle):
    @property
    def vehicle_type(self) -> VehicleType:
        return VehicleType.LONG_DISTANCE

    def service_interval_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def estimated_range_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def describe(self) -> str:
        raise NotImplementedError("TODO #2")


class ShortDistanceTruck(Vehicle):
    @property
    def vehicle_type(self) -> VehicleType:
        return VehicleType.SHORT_DISTANCE

    def service_interval_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def estimated_range_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def describe(self) -> str:
        raise NotImplementedError("TODO #2")


class TriCycle(Vehicle):
    """Hint for your 'inheritance risk' answer: a tri-cycle is NOT a truck. Say how you avoided
    forcing truck-only behaviour onto it (e.g. composition, or keeping the base class minimal)."""

    @property
    def vehicle_type(self) -> VehicleType:
        return VehicleType.TRI_CYCLE

    def service_interval_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def estimated_range_km(self) -> int:
        raise NotImplementedError("TODO #2")

    def describe(self) -> str:
        raise NotImplementedError("TODO #2")
