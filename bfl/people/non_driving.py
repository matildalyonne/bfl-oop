"""OWNER #1 - PEOPLE.  File: NonDriving + FinanceStaff / HRStaff / Mechanic.

RULES TO ENFORCE:
  * branch non-empty
  * salary >= MIN_NONDRIVING_SALARY (constants.py)   [chk_salary]
  * make calculate_pay() / describe() / introduce() DIFFER per subclass so the polymorphism demo
    is meaningful (e.g. Mechanic adds a per-job allowance via record_job(); FinanceStaff a bonus).

CONTRACT: Mechanic is what MaintenanceLog (owner #4) takes as `mechanic`.
"""
from __future__ import annotations

from abc import ABC
from datetime import date

from bfl.core.enums import Role

from .staff import Staff


class NonDriving(Staff, ABC):
    def __init__(self, *, first_name: str, last_name: str, email: str, phone: str,
                 address: str, date_of_appointment: date, dob: date,
                 branch: str, salary: int, staff_id: int | None = None) -> None:
        super().__init__(first_name=first_name, last_name=last_name, email=email, phone=phone,
                         address=address, date_of_appointment=date_of_appointment, dob=dob,
                         staff_id=staff_id)
        # TODO(#1): validate + store branch, salary (setter for salary with the same rule)
        raise NotImplementedError("TODO #1")

    # TODO(#1): properties branch, salary; calculate_pay() default = salary


class FinanceStaff(NonDriving):
    @property
    def role(self) -> Role:
        return Role.FINANCE

    def describe(self) -> str:
        raise NotImplementedError("TODO #1")


class HRStaff(NonDriving):
    @property
    def role(self) -> Role:
        return Role.HR

    def describe(self) -> str:
        raise NotImplementedError("TODO #1")


class Mechanic(NonDriving):
    @property
    def role(self) -> Role:
        return Role.MECHANIC

    def describe(self) -> str:
        raise NotImplementedError("TODO #1")
