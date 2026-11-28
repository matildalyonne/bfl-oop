"""OWNER #5 - CUSTOMERS & FINANCE.  File: PaymentService (cross-object payment rules).

  * quote(trip) -> int: pricing_for(trip.vehicle.vehicle_type).calculate(trip.route.distance_km, trip.cargo_weight_kg)
  * total_paid(trip): sum of COMPLETED payments only
  * balance_due(trip) = quote - total_paid
  * pay(trip, method, amount, **details) -> Payment: builds the right Payment subclass, REJECTS overpayment
    (amount > balance_due) and payments on trips that are not allowed yet (decide + document: completed only?)
  * outstanding() / failed() mirror v_fin_outstanding / v_fin_failed_payments
  * publish INSERT/UPDATE events via bfl.core.events

PaymentService - rules that span objects (trip + payments + vehicles).
Rule ownership: a single Payment validates its own data; anything that needs the trip, the other
payments or the vehicle list lives here.
"""
from __future__ import annotations

from bfl.core.enums import AuditAction, PaymentMethod, PaymentStatus, TripStatus, VehicleStatus
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.core.validators import require_enum, require_positive

from .payment import CardPayment, CashPayment, MobileMoneyPayment, Payment, require_amount
from .pricing import pricing_for

FINE_PERCENT = 10   # fine for editing/deleting an en-route trip = 10% of the quote ...
MIN_FINE = 20_000   # ... but never less than this (UGX)

UNPAID, PARTIAL, PAID = "unpaid", "partial", "paid"

_BUILDERS: dict[PaymentMethod, type[Payment]] = {
    PaymentMethod.CASH: CashPayment,
    PaymentMethod.CARD: CardPayment,
    PaymentMethod.MOBILE_MONEY: MobileMoneyPayment,
}


class PaymentService:
    """Quotes trips, takes payments, and answers 'how much is still owed?'."""

    def __init__(self, payments: list | None = None) -> None:
        self._payments: list[Payment] = list(payments or [])

    @property
    def payments(self) -> tuple:
        """All payments (read-only copy)."""
        return tuple(self._payments)

    # --- money questions --------
    def quote(self, trip) -> int:
        """Price of the trip, from the pricing strategy of its vehicle type."""
        strategy = pricing_for(trip.vehicle.vehicle_type)
        return strategy.calculate(trip.route.distance_km, trip.cargo_weight_kg)

    def payments_for(self, trip) -> list:
        """Every payment (any status) made against this trip."""
        return [p for p in self._payments if p.trip == trip]

    def total_paid(self, trip) -> int:
        """Sum of COMPLETED payments only - failed and pending ones do not count."""
        return sum(p.amount for p in self.payments_for(trip)
                   if p.status is PaymentStatus.COMPLETED)

    def balance_due(self, trip) -> int:
        """quote - total_paid (never negative)."""
        return max(0, self.quote(trip) - self.total_paid(trip))

    def settlement_status(self, trip) -> str:
        """'unpaid', 'partial' or 'paid'."""
        paid = self.total_paid(trip)
        if paid == 0:
            return UNPAID
        return PAID if paid >= self.quote(trip) else PARTIAL

    # --- taking a payment ---------------
    def pay(self, trip, method: PaymentMethod, amount: int, **details) -> Payment:
        """Create the right Payment subclass, reject overpayment, then process it.

        Raises IllegalStateError if the trip is not completed yet, ValidationError for bad data
        (including paying more than the balance). A declined payment is returned with status
        FAILED and does not reduce the balance.
        """
        method = require_enum(method, PaymentMethod, "payment method")
        amount = require_amount(amount)
        if trip.status is not TripStatus.COMPLETED:
            raise IllegalStateError("Payments are only accepted for completed trips.")
        due = self.balance_due(trip)
        if amount > due:
            raise ValidationError(
                f"Overpayment: UGX {amount:,} is more than the balance due (UGX {due:,}).")
        try:
            payment = _BUILDERS[method](trip=trip, amount=amount, **details)
        except TypeError as exc:
            raise ValidationError(f"Invalid details for {method.value} payment: {exc}") from None
        self._payments.append(payment)
        events.publish(AuditAction.INSERT, "payment", payment.id)
        payment.process()  # publishes its own UPDATE event
        return payment

    # --- reports (mirror v_fin_outstanding / v_fin_failed_payments) ----
    def outstanding(self, trips=None) -> list:
        """Completed trips that still owe money.

        Pass every trip (e.g. company.trips) to include trips with no payment yet; without it
        only trips that already have a payment are checked.
        """
        pool = list(trips) if trips is not None else [p.trip for p in self._payments]
        seen: list = []
        for trip in pool:
            if trip in seen or trip.status is not TripStatus.COMPLETED:
                continue
            seen.append(trip)
        return [t for t in seen if self.balance_due(t) > 0]

    def failed(self) -> list:
        """All FAILED payments."""
        return [p for p in self._payments if p.status is PaymentStatus.FAILED]

    def fine_for_modification(self, trip) -> int:
        """Fine (UGX) for editing or deleting a trip: only an EN_ROUTE trip is fined."""
        if trip.status is not TripStatus.EN_ROUTE:
            return 0
        return max(MIN_FINE, self.quote(trip) * FINE_PERCENT // 100)

    def offer_vehicles(self, vehicles, weight_kg: int) -> list:
        """Only AVAILABLE vehicles that can carry the cargo are offered to a customer."""
        require_positive(weight_kg, "weight_kg")
        return [v for v in vehicles
                if v.status is VehicleStatus.AVAILABLE and v.can_carry(weight_kg)]


