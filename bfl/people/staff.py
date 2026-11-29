"""Abstract base class for all employees."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from bfl.core.base import Describable, Entity
from bfl.core.enums import Role
from bfl.core.validators import (require_min_age, require_non_empty, require_email,
                                 require_phone, require_date, require_not_future)


class Staff(Entity, Describable, ABC):
    """Shared employee details and behaviour."""

    _id_scope = "staff"

    def __init__(self, *, first_name: str, last_name: str, email: str, phone: str,
                 address: str, date_of_appointment: date, dob: date,
                 staff_id: int | None = None) -> None:
        super().__init__(staff_id)
        self._first_name = require_non_empty(first_name, "first name")
        self._last_name = require_non_empty(last_name, "last name")
        self._email = require_email(email)
        self._phone = require_phone(phone)
        self._address = require_non_empty(address, "address")
        self._date_of_appointment = require_not_future(date_of_appointment, "date of appointment")
        self._dob = require_date(dob, "date of birth")
        require_min_age(self._dob, self._date_of_appointment)

    @property
    def first_name(self) -> str:
        return self._first_name

    @property
    def last_name(self) -> str:
        return self._last_name

    @property
    def full_name(self) -> str:
        return f"{self._first_name} {self._last_name}"

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = require_email(value)

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = require_phone(value)

    @property
    def address(self) -> str:
        return self._address

    @address.setter
    def address(self, value: str) -> None:
        self._address = require_non_empty(value, "address")

    @property
    def date_of_appointment(self) -> date:
        return self._date_of_appointment

    @property
    def dob(self) -> date:
        return self._dob

    @property
    @abstractmethod
    def role(self) -> Role:
        """Role assigned to this staff subclass."""

    @abstractmethod
    def calculate_pay(self) -> int:
        """Return the employee's pay in UGX."""

    @abstractmethod
    def describe(self) -> str:
        """Return a short description specific to the staff type."""

    def introduce(self) -> str:
        return f"I am {self.full_name}, a {self.role.value}. {self.describe()}"
