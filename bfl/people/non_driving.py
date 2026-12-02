"""Non-driving staff and their specialised roles."""
from __future__ import annotations

from datetime import date

from bfl.core import constants
from bfl.core.enums import Role
from bfl.core.validators import require_non_empty, require_non_negative
from .staff import Staff


class NonDriving(Staff):
    def __init__(self, *, first_name: str, last_name: str, email: str, phone: str,
                 address: str, date_of_appointment: date, dob: date,
                 branch: str, salary: int, staff_id: int | None = None) -> None:
        super().__init__(first_name=first_name, last_name=last_name, email=email, phone=phone,
                         address=address, date_of_appointment=date_of_appointment, dob=dob,
                         staff_id=staff_id)
        self._branch = require_non_empty(branch, "branch")
        self.salary = salary

    @property
    def branch(self) -> str:
        return self._branch

    @property
    def salary(self) -> int:
        return self._salary

    @salary.setter
    def salary(self, value: int) -> None:
        value = require_non_negative(value, "salary")
        if not isinstance(value, int) or value < constants.MIN_NONDRIVING_SALARY:
            from bfl.core.exceptions import ValidationError
            raise ValidationError(f"Salary must be at least {constants.MIN_NONDRIVING_SALARY} UGX.")
        self._salary = value

    def calculate_pay(self) -> int:
        return self._salary


class FinanceStaff(NonDriving):
    @property
    def role(self) -> Role:
        return Role.FINANCE

    def describe(self) -> str:
        return f"Finance staff member at {self.branch}; monthly salary UGX {self.salary:,}."


class HRStaff(NonDriving):
    @property
    def role(self) -> Role:
        return Role.HR

    def describe(self) -> str:
        return f"Human resources staff member at {self.branch}; monthly salary UGX {self.salary:,}."


class Mechanic(NonDriving):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._jobs_completed = 0

    @property
    def role(self) -> Role:
        return Role.MECHANIC

    @property
    def jobs_completed(self) -> int:
        return self._jobs_completed

    def record_job(self) -> None:
        self._jobs_completed += 1

    def calculate_pay(self) -> int:
        # A modest per-job allowance makes mechanic pay behaviour distinct.
        return self.salary + self._jobs_completed * 10_000

    def describe(self) -> str:
        return (f"Mechanic at {self.branch}; {self._jobs_completed} job(s) completed, "
                f"pay UGX {self.calculate_pay():,} including job allowances.")
