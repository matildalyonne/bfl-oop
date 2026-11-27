"""OWNER #5 - CUSTOMERS & FINANCE.  File: Customer.

(Lives in its own package so Trip can import it without a circular dependency with finance.)

RULES TO ENFORCE:
  * name, nature_of_company non-empty
  * location valid ('Place, Area' - validators.require_location)
  * phone valid (12 digits), email valid; both unique across customers (Company checks uniqueness)
OPTIONAL extra for your polymorphism story: CorporateCustomer / IndividualCustomer subclasses
with a different discount_rate() used by pricing.
"""
from __future__ import annotations

from bfl.core.base import Describable, Entity


class Customer(Entity, Describable):
    _id_scope = "customer"

    def __init__(self, *, name: str, location: str, phone: str, email: str,
                 nature_of_company: str, customer_id: int | None = None) -> None:
        super().__init__(customer_id)
        # TODO(#5): validate + store; properties with validating setters
        raise NotImplementedError("TODO #5")

    def describe(self) -> str:
        raise NotImplementedError("TODO #5")
