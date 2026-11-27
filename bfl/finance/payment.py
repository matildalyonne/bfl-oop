"""OWNER #5 - CUSTOMERS & FINANCE.  File: Payment hierarchy.

MILESTONES you can claim here: 3 (inheritance), 4 (polymorphism: process()/fee()), 5 (no overpayment).

RULES TO ENFORCE  [chk_amount]:
  * amount > 0 (integer UGX); status starts PENDING and is READ-ONLY (changed only by process())
  * process(): PENDING -> COMPLETED or FAILED; a processed payment cannot be processed again
  * each subclass validates DIFFERENTLY: CardPayment (card_last4 = 4 digits), MobileMoneyPayment
    (msisdn = valid 12-digit phone), CashPayment (e.g. no fee / a cash cap - decide + document)
  * fee() differs per method; net_amount() = amount - fee()
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from bfl.core.base import Describable, Entity
from bfl.core.enums import PaymentMethod, PaymentStatus


class Payment(Entity, Describable, ABC):
    _id_scope = "payment"

    def __init__(self, *, trip, amount: int, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        super().__init__(payment_id)
        # TODO(#5): validate + store; pay_date defaults to clock.today()
        raise NotImplementedError("TODO #5")

    @property
    @abstractmethod
    def method(self) -> PaymentMethod: ...

    @property
    def status(self) -> PaymentStatus:
        raise NotImplementedError("TODO #5")

    @abstractmethod
    def fee(self) -> int: ...

    @abstractmethod
    def process(self) -> None: ...

    def net_amount(self) -> int:
        raise NotImplementedError("TODO #5")


class CashPayment(Payment):
    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.CASH

    def fee(self) -> int:
        raise NotImplementedError("TODO #5")

    def process(self) -> None:
        raise NotImplementedError("TODO #5")

    def describe(self) -> str:
        raise NotImplementedError("TODO #5")


class CardPayment(Payment):
    def __init__(self, *, trip, amount: int, card_last4: str, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        super().__init__(trip=trip, amount=amount, pay_date=pay_date, payment_id=payment_id)
        raise NotImplementedError("TODO #5")

    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.CARD

    def fee(self) -> int:
        raise NotImplementedError("TODO #5")

    def process(self) -> None:
        raise NotImplementedError("TODO #5")

    def describe(self) -> str:
        raise NotImplementedError("TODO #5")


class MobileMoneyPayment(Payment):
    def __init__(self, *, trip, amount: int, msisdn: str, pay_date: date | None = None,
                 payment_id: int | None = None) -> None:
        super().__init__(trip=trip, amount=amount, pay_date=pay_date, payment_id=payment_id)
        raise NotImplementedError("TODO #5")

    @property
    def method(self) -> PaymentMethod:
        return PaymentMethod.MOBILE_MONEY

    def fee(self) -> int:
        raise NotImplementedError("TODO #5")

    def process(self) -> None:
        raise NotImplementedError("TODO #5")

    def describe(self) -> str:
        raise NotImplementedError("TODO #5")
