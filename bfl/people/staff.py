"""OWNER #1 - PEOPLE.  File: abstract Staff base class.

MILESTONES you can claim here: 2 (encapsulation + validation), 3 (inheritance), 4 (polymorphism).

RULES TO ENFORCE (from tables/constraints/triggers):
  * names trimmed and non-empty; email lower-cased + valid; phone valid (12 digits); address valid
  * date_of_appointment is not in the future
  * staff must be >= 18 at appointment (validators.require_min_age)
  * dob is READ-ONLY after creation (no setter)  [trg_staff_bu]
  * email / phone / address have validating setters
Use bfl.core.validators for every check. Raise ValidationError (bad data) only.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from bfl.core.base import Describable, Entity
from bfl.core.enums import Role


class Staff(Entity, Describable, ABC):
    """Abstract base for every employee. Shared fields live HERE (code reuse)."""

    _id_scope = "staff"   # Driver / Mechanic / ... all share one staffID counter

    def __init__(self, *, first_name: str, last_name: str, email: str, phone: str,
                 address: str, date_of_appointment: date, dob: date,
                 staff_id: int | None = None) -> None:
        super().__init__(staff_id)
        # TODO(#1): validate + store as private attributes (self._first_name ...)
        raise NotImplementedError("TODO #1")

    # --- read-only / validated properties to provide ---
    # first_name, last_name, full_name, email (setter), phone (setter), address (setter),
    # date_of_appointment, dob (NO setter)

    @property
    @abstractmethod
    def role(self) -> Role:
        """Each subclass returns its Role (used by AccessControl)."""

    @abstractmethod
    def calculate_pay(self) -> int:
        """POLYMORPHIC: Driver -> total_wage, NonDriving -> salary (+ extras if you like)."""

    def introduce(self) -> str:
        """TODO(#1): concrete method built on full_name + role + describe()."""
        raise NotImplementedError("TODO #1")
