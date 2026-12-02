"""OWNER #5 - CUSTOMERS & FINANCE.  File: Customer.

(Lives in its own package so Trip can import it without a circular dependency with finance.)

RULES TO ENFORCE:
  * name, nature_of_company non-empty
  * location valid ('Place, Area' - validators.require_location)
  * phone valid (12 digits), email valid; both unique across customers (Company checks uniqueness)
OPTIONAL extra for your polymorphism story: CorporateCustomer / IndividualCustomer subclasses
with a different discount_rate() used by pricing.

Customer - a company that books trips with BFL.
Encapsulation: every field is private (``_name`` ...) and exposed through a property whose
setter validates with ``bfl.core.validators``. Uniqueness of phone/email across customers is
checked by ``Company`` (owner #6), because it spans objects.
"""
from __future__ import annotations

from bfl.core.base import Describable, Entity
from bfl.core.enums import AuditAction
from bfl.core.events import events
from bfl.core.exceptions import ValidationError
from bfl.core.validators import (
    require_email,
    require_location,
    require_non_empty,
    require_phone,
)


class Customer(Entity, Describable):
    """A customer. Not a Staff subclass: customers never get wages or permissions."""

    _id_scope = "customer"

    def __init__(self, *, name: str, location: str, phone: str, email: str,
                 nature_of_company: str, customer_id: int | None = None) -> None:
        # Validate everything first so a bad customer never consumes an auto-increment id.
        name = require_non_empty(name, "name")
        nature_of_company = require_non_empty(nature_of_company, "nature of company")
        location = require_location(location)
        phone = require_phone(phone)
        email = require_email(email)
        super().__init__(customer_id)
        self._name = name
        self._nature_of_company = nature_of_company
        self._location = location
        self._phone = phone
        self._email = email

    # --- validating properties -------------------------------------------------------------
    @property
    def name(self) -> str:
        """Customer (company) name."""
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = require_non_empty(value, "name")
        self._changed()

    @property
    def nature_of_company(self) -> str:
        """What the company does (e.g. 'Wholesale grain')."""
        return self._nature_of_company

    @nature_of_company.setter
    def nature_of_company(self, value: str) -> None:
        self._nature_of_company = require_non_empty(value, "nature of company")
        self._changed()

    @property
    def location(self) -> str:
        """Address in the form 'Place, Area'."""
        return self._location

    @location.setter
    def location(self, value: str) -> None:
        self._location = require_location(value)
        self._changed()

    @property
    def phone(self) -> str:
        """Exactly 12 digits."""
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = require_phone(value)
        self._changed()

    @property
    def email(self) -> str:
        """Lower-cased e-mail address."""
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = require_email(value)
        self._changed()

    # --- behaviour -------------------------------------------------------------------------
    def _changed(self) -> None:
        events.publish(AuditAction.UPDATE, "customer", self.id)

    def describe(self) -> str:
        """One-line description of the customer."""
        return (f"Customer #{self.id}: {self._name} ({self._nature_of_company}), "
                f"{self._location}, {self._phone}, {self._email}")

    def to_dict(self) -> dict:
        """Plain-data form used by the JSON repository."""
        return {
            "id": self.id,
            "name": self._name,
            "location": self._location,
            "phone": self._phone,
            "email": self._email,
            "nature_of_company": self._nature_of_company,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Customer:
        """Rebuild a customer; validation runs again, so a corrupt file cannot load."""
        try:
            return cls(
                name=data["name"],
                location=data["location"],
                phone=data["phone"],
                email=data["email"],
                nature_of_company=data["nature_of_company"],
                customer_id=data.get("id"),
            )
        except KeyError as exc:
            raise ValidationError(f"Missing field in customer data: {exc}") from None
