"""OWNER #5 - CUSTOMERS & FINANCE.  File: pricing strategies (Strategy pattern = polymorphism).

  * calculate(distance_km, weight_kg) -> int UGX, always > 0, integer money
  * each subclass uses a DIFFERENT formula (rate per km, weight surcharge, minimum charge...)
  * pricing_for(vehicle_type) returns the right strategy (factory)  -> new vehicle type = new class only

Pricing strategies (Strategy pattern = polymorphism).
price = distance_km x weight_units x rate_per_unit, never below the minimum charge, where one
weight unit is 100 kg (rounded up). All amounts are integer UGX. Each vehicle type has its own
rate and minimum. To add a new vehicle type: write one new subclass and register it in
``_STRATEGIES`` - nothing else changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from bfl.core.enums import VehicleType
from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_enum

WEIGHT_UNIT_KG = 100  # cargo is billed per started 100 kg

LONG_RATE, LONG_MINIMUM = 50, 200_000
SHORT_RATE, SHORT_MINIMUM = 40, 80_000
TRICYCLE_RATE, TRICYCLE_MINIMUM = 25, 10_000


def _require_whole(value: int, field: str) -> int:
    """Distance / weight must be positive whole numbers (no floats, no bools)."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{field} must be a whole number greater than 0.")
    return value


def _weight_units(weight_kg: int) -> int:
    return -(-weight_kg // WEIGHT_UNIT_KG)  # ceiling division, integers only


class PricingStrategy(ABC):
    """Abstract price calculator. Subclasses decide the rate and minimum charge."""

    @abstractmethod
    def calculate(self, distance_km: int, weight_kg: int) -> int:
        """Return the trip price in whole UGX (always > 0)."""

    @staticmethod
    def _price(distance_km: int, weight_kg: int, rate: int, minimum: int) -> int:
        distance_km = _require_whole(distance_km, "distance_km")
        weight_kg = _require_whole(weight_kg, "weight_kg")
        return max(minimum, distance_km * _weight_units(weight_kg) * rate)


class LongDistancePricing(PricingStrategy):
    """Long-distance trucks."""

    def calculate(self, distance_km: int, weight_kg: int) -> int:
        return self._price(distance_km, weight_kg, LONG_RATE, LONG_MINIMUM)


class ShortDistancePricing(PricingStrategy):
    """Short-distance trucks."""

    def calculate(self, distance_km: int, weight_kg: int) -> int:
        return self._price(distance_km, weight_kg, SHORT_RATE, SHORT_MINIMUM)


class TriCyclePricing(PricingStrategy):
    """Tri-cycles (small loads, cheapest)."""

    def calculate(self, distance_km: int, weight_kg: int) -> int:
        return self._price(distance_km, weight_kg, TRICYCLE_RATE, TRICYCLE_MINIMUM)


_STRATEGIES: dict[VehicleType, type[PricingStrategy]] = {
    VehicleType.LONG_DISTANCE: LongDistancePricing,
    VehicleType.SHORT_DISTANCE: ShortDistancePricing,
    VehicleType.TRI_CYCLE: TriCyclePricing,
}


def pricing_for(vehicle_type: VehicleType) -> PricingStrategy:
    """Factory: the pricing strategy for a vehicle type."""
    vehicle_type = require_enum(vehicle_type, VehicleType, "vehicle type")
    return _STRATEGIES[vehicle_type]()
