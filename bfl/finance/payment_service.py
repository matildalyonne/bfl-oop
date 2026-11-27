"""OWNER #5 - CUSTOMERS & FINANCE.  File: PaymentService (cross-object payment rules).

  * quote(trip) -> int: pricing_for(trip.vehicle.vehicle_type).calculate(trip.route.distance_km, trip.cargo_weight_kg)
  * total_paid(trip): sum of COMPLETED payments only
  * balance_due(trip) = quote - total_paid
  * pay(trip, method, amount, **details) -> Payment: builds the right Payment subclass, REJECTS overpayment
    (amount > balance_due) and payments on trips that are not allowed yet (decide + document: completed only?)
  * outstanding() / failed() mirror v_fin_outstanding / v_fin_failed_payments
  * publish INSERT/UPDATE events via bfl.core.events
"""
from __future__ import annotations

from bfl.core.enums import PaymentMethod


class PaymentService:
    def __init__(self, payments: list | None = None) -> None:
        raise NotImplementedError("TODO #5")

    @property
    def payments(self) -> tuple:
        raise NotImplementedError("TODO #5")

    def quote(self, trip) -> int:
        raise NotImplementedError("TODO #5")

    def total_paid(self, trip) -> int:
        raise NotImplementedError("TODO #5")

    def balance_due(self, trip) -> int:
        raise NotImplementedError("TODO #5")

    def pay(self, trip, method: PaymentMethod, amount: int, **details):
        raise NotImplementedError("TODO #5")

    def payments_for(self, trip) -> list:
        raise NotImplementedError("TODO #5")

    def outstanding(self) -> list:
        raise NotImplementedError("TODO #5")

    def failed(self) -> list:
        raise NotImplementedError("TODO #5")
