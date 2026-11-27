"""OWNER #5 - CUSTOMERS & FINANCE.  File: pricing strategies (Strategy pattern = polymorphism).

  * calculate(distance_km, weight_kg) -> int UGX, always > 0, integer money
  * each subclass uses a DIFFERENT formula (rate per km, weight surcharge, minimum charge...)
  * pricing_for(vehicle_type) returns the right strategy (factory)  -> new vehicle type = new class only
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from bfl.core.enums import VehicleType


class PricingStrategy(ABC):
    @abstractmethod
    def calculate(self, distance_km: int, weight_kg: int) -> int: ...


class LongDistancePricing(PricingStrategy):
    def calculate(self, distance_km: int, weight_kg: int) -> int:
        raise NotImplementedError("TODO #5")


class ShortDistancePricing(PricingStrategy):
    def calculate(self, distance_km: int, weight_kg: int) -> int:
        raise NotImplementedError("TODO #5")


class TriCyclePricing(PricingStrategy):
    def calculate(self, distance_km: int, weight_kg: int) -> int:
        raise NotImplementedError("TODO #5")


def pricing_for(vehicle_type: VehicleType) -> PricingStrategy:
    raise NotImplementedError("TODO #5")
