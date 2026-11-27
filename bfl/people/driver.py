"""OWNER #1 - PEOPLE.  File: Driver.

RULES TO ENFORCE:
  * licence_number: 8 digits  (validators.require_licence_number)
  * total_wage >= 0 and can ONLY increase via credit_wage()  -> no public setter  [trg_driver_bu]
  * traffic_violations >= 0 and can NEVER decrease -> only add_violation()  [trg_driver_bu]
  * a Driver is never also NonDriving: enforced by the class hierarchy itself
    (be ready to explain why that beats the DB trigger).

CONTRACT other modules rely on - do not change names/signatures without telling the group:
    Driver.is_eligible(vehicle_type: VehicleType) -> bool
    Driver.credit_wage(amount: int) -> None
    Driver.add_violation() -> None
    Driver.total_wage / .traffic_violations / .licence_number   (read-only properties)
"""
from __future__ import annotations

from datetime import date

from bfl.core.enums import DriverDistance, LicenceCode, MedicalGrade, Role, VehicleType

from .staff import Staff


class Driver(Staff):
    def __init__(self, *, first_name: str, last_name: str, email: str, phone: str,
                 address: str, date_of_appointment: date, dob: date,
                 licence_number: str, licence_code: LicenceCode,
                 distance: DriverDistance, medical: MedicalGrade,
                 traffic_violations: int = 0, total_wage: int = 0,
                 staff_id: int | None = None) -> None:
        super().__init__(first_name=first_name, last_name=last_name, email=email, phone=phone,
                         address=address, date_of_appointment=date_of_appointment, dob=dob,
                         staff_id=staff_id)
        # TODO(#1): validate + store licence/code/distance/medical/violations/wage
        raise NotImplementedError("TODO #1")

    @property
    def role(self) -> Role:
        return Role.DRIVER

    def is_eligible(self, vehicle_type: VehicleType) -> bool:
        """TODO(#1): licence code + distance class + violations <= MAX_VIOLATIONS (+ medical?).
        Write your licence-code -> vehicle-type mapping in docs/assumptions.md."""
        raise NotImplementedError("TODO #1")

    def add_violation(self) -> None:
        raise NotImplementedError("TODO #1")

    def credit_wage(self, amount: int) -> None:
        """The ONLY way wage increases. amount must be > 0."""
        raise NotImplementedError("TODO #1")

    def calculate_pay(self) -> int:
        raise NotImplementedError("TODO #1")

    def describe(self) -> str:
        raise NotImplementedError("TODO #1")
