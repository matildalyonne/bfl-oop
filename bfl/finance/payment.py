"""OWNER #5 - CUSTOMERS & FINANCE.  File: Payment hierarchy.

MILESTONES you can claim here: 3 (inheritance), 4 (polymorphism: process()/fee()), 5 (no overpayment).

RULES TO ENFORCE  [chk_amount]:
  * amount > 0 (integer UGX); status starts PENDING and is READ-ONLY (changed only by process())
  * process(): PENDING -> COMPLETED or FAILED; a processed payment cannot be processed again
  * each subclass validates DIFFERENTLY: CardPayment (card_last4 = 4 digits), MobileMoneyPayment
    (msisdn = valid 12-digit phone), CashPayment (e.g. no fee / a cash cap - decide + document)
  * fee() differs per method; net_amount() = amount - fee()

Payment hierarchy.
Payment (abstract) -> CashPayment, CardPayment, MobileMoneyPayment.

* amount is a positive integer (UGX); status starts PENDING and is read-only - only
  process() (through _settle) can move it to COMPLETED or FAILED, exactly once.
* Each subclass validates differently (cash cap / card last 4 digits / MSISDN) and charges a
  different fee()  -> polymorphism.
* No real payment system: the "gateway" is simulated. A card whose last 4 digits are 0000, or a
  mobile-money number ending in 0000, is declined (handy for demos and tests).
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from datetime import date

from bfl.core import clock
from bfl.core.base import Describable, Entity
from bfl.core.enums import AuditAction, PaymentMethod, PaymentStatus
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.core.validators import require_enum, require_not_future, require_phone

MAX_CASH_PAYMENT = 5_000_000   # a single cash payment may not exceed this (UGX)
CARD_FEE_PERCENT = 2
MOBILE_FREE_BELOW = 5_000      # mobile money: free below this amount
MOBILE_PERCENT_UP_TO = 100_000  # 1% up to here, flat fee above
MOBILE_FLAT_FEE = 1_000
DECLINED_SUFFIX = "0000"       # simulated gateway decline

_LAST4_RE = r"[0-9]{4}"


def require_amount(value, field: str = "amount") -> int:
    """Amount must be a whole number of UGX greater than 0 (no floats, no bools)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be a whole number of UGX.")
    if value <= 0:
        raise ValidationError(f"{field} must be greater than 0.")
    return value


def _percent_ceil(amount: int, percent: int) -> int:
    """percent% of amount, rounded up, integers only."""
    return (amount * percent + 99) // 100


def _require_last4(value) -> str:
    if not isinstance(value, str) or not re.fullmatch(_LAST4_RE, value):
        raise ValidationError("card_last4 must be exactly 4 digits.")
    return value


class Payment(Entity, Describable, ABC):
    """Abstract payment against one trip. Money fields are private and read-only."""

    _id_scope = "payment"

    def __init__(self, *, trip, amount: int, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        if trip is None:
            raise ValidationError("A payment must belong to a trip.")
        amount = require_amount(amount)
        pay_date = require_not_future(
            pay_date if pay_date is not None else clock.today(), "payment date")
        super().__init__(payment_id)
        self._trip = trip
        self._amount = amount
        self._pay_date = pay_date
        self._status = PaymentStatus.PENDING

    # --- read-only state ------------
    @property
    def trip(self):
        """The trip this payment is for."""
        return self._trip

    @property
    def amount(self) -> int:
        """Gross amount in UGX."""
        return self._amount

    @property
    def pay_date(self) -> date:
        """Date of the payment."""
        return self._pay_date

    @property
    def status(self) -> PaymentStatus:
        """PENDING until process() runs, then COMPLETED or FAILED. Never set directly."""
        return self._status

    @property
    @abstractmethod
    def method(self) -> PaymentMethod:
        """How the customer paid."""

    # --- polymorphic behaviour ------------------
    @abstractmethod
    def fee(self) -> int:
        """Transaction fee in UGX; differs per method."""

    @abstractmethod
    def process(self) -> None:
        """Run the (simulated) payment: PENDING -> COMPLETED or FAILED, once only."""

    def net_amount(self) -> int:
        """What BFL receives after the fee."""
        return self._amount - self.fee()

    # --- shared helpers for subclasses -------------
    def _require_pending(self) -> None:
        if self._status is not PaymentStatus.PENDING:
            raise IllegalStateError(
                f"Payment #{self.id} is already {self._status.value} and cannot be processed again.")

    def _settle(self, succeeded: bool) -> None:
        """The only place that changes status."""
        self._require_pending()
        self._status = PaymentStatus.COMPLETED if succeeded else PaymentStatus.FAILED
        events.publish(AuditAction.UPDATE, "payment", self.id)

    def describe(self) -> str:
        """One-line description of the payment."""
        return (f"{self.method.value.title()} payment #{self.id}: UGX {self._amount:,} "
                f"for trip #{self._trip.id} [{self._status.value}]")

    # --- persistence -----------------------------------------------------------------------
    def _extra_to_dict(self) -> dict:
        return {}

    @classmethod
    def _extra_kwargs(cls, data: dict) -> dict:
        return {}

    def to_dict(self) -> dict:
        """Plain-data form used by the JSON repository (the trip is stored by id)."""
        return {
            "id": self.id,
            "trip_id": self._trip.id,
            "method": self.method.value,
            "amount": self._amount,
            "pay_date": self._pay_date.isoformat(),
            "status": self._status.value,
            **self._extra_to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict, *, trip) -> Payment:
        """Rebuild the right subclass. The repository passes in the already-loaded trip."""
        try:
            method = require_enum(data["method"], PaymentMethod, "method")
            target = _PAYMENT_CLASSES[method] if cls is Payment else cls
            payment = target(
                trip=trip,
                amount=data["amount"],
                pay_date=date.fromisoformat(data["pay_date"]),
                payment_id=data.get("id"),
                **target._extra_kwargs(data),
            )
        except ValidationError:
            raise
        except KeyError as exc:
            raise ValidationError(f"Missing field in payment data: {exc}") from None
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Invalid payment data: {exc}") from None
        payment._status = require_enum(data.get("status", "pending"), PaymentStatus, "status")
        return payment


class CashPayment(Payment):
    """Cash handed over. No fee, but a single payment is capped."""

    def __init__(self, *, trip, amount: int, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        if require_amount(amount) > MAX_CASH_PAYMENT:
            raise ValidationError(f"Cash payments are limited to UGX {MAX_CASH_PAYMENT:,}.")
        super().__init__(trip=trip, amount=amount, pay_date=pay_date, payment_id=payment_id)

    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.CASH

    def fee(self) -> int:
        return 0

    def process(self) -> None:
        """Cash in hand always succeeds."""
        self._require_pending()
        self._settle(True)


class CardPayment(Payment):
    """Card payment. Keeps only the last 4 digits (never the full number)."""

    def __init__(self, *, trip, amount: int, card_last4: str, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        card_last4 = _require_last4(card_last4)
        super().__init__(trip=trip, amount=amount, pay_date=pay_date, payment_id=payment_id)
        self._card_last4 = card_last4

    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.CARD

    @property
    def card_last4(self) -> str:
        """Last 4 digits of the card."""
        return self._card_last4

    def fee(self) -> int:
        return _percent_ceil(self._amount, CARD_FEE_PERCENT)

    def process(self) -> None:
        """Simulated gateway: cards ending 0000 are declined."""
        self._require_pending()
        self._settle(self._card_last4 != DECLINED_SUFFIX)

    def describe(self) -> str:
        return f"{super().describe()} (card ****{self._card_last4})"

    def _extra_to_dict(self) -> dict:
        return {"card_last4": self._card_last4}

    @classmethod
    def _extra_kwargs(cls, data: dict) -> dict:
        return {"card_last4": data.get("card_last4")}


class MobileMoneyPayment(Payment):
    """Mobile-money payment from a 12-digit MSISDN. Tiered fee."""

    def __init__(self, *, trip, amount: int, msisdn: str, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        msisdn = require_phone(msisdn, "msisdn")
        super().__init__(trip=trip, amount=amount, pay_date=pay_date, payment_id=payment_id)
        self._msisdn = msisdn

    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.MOBILE_MONEY

    @property
    def msisdn(self) -> str:
        """Paying phone number (12 digits)."""
        return self._msisdn

    def fee(self) -> int:
        if self._amount < MOBILE_FREE_BELOW:
            return 0
        if self._amount <= MOBILE_PERCENT_UP_TO:
            return _percent_ceil(self._amount, 1)
        return MOBILE_FLAT_FEE

    def process(self) -> None:
        """Simulated network: numbers ending 0000 fail."""
        self._require_pending()
        self._settle(not self._msisdn.endswith(DECLINED_SUFFIX))

    def describe(self) -> str:
        return f"{super().describe()} (from {self._msisdn})"

    def _extra_to_dict(self) -> dict:
        return {"msisdn": self._msisdn}

    @classmethod
    def _extra_kwargs(cls, data: dict) -> dict:
        return {"msisdn": data.get("msisdn")}


_PAYMENT_CLASSES: dict[PaymentMethod, type[Payment]] = {
    PaymentMethod.CASH: CashPayment,
    PaymentMethod.CARD: CardPayment,
    PaymentMethod.MOBILE_MONEY: MobileMoneyPayment,
}
