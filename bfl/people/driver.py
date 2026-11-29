"""Driver employee and driver-specific business rules."""
from __future__ import annotations

from datetime import date

from bfl.core import constants
from bfl.core.enums import DriverDistance, LicenceCode, MedicalGrade, Role, VehicleType
from bfl.core.exceptions import ValidationError
from bfl.core.validators import (require_enum, require_licence_number,
                                 require_non_negative, require_positive)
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
        self._licence_number = require_licence_number(licence_number)
        self._licence_code = require_enum(licence_code, LicenceCode, "licence code")
        self._distance = require_enum(distance, DriverDistance, "driver distance")
        self._medical = require_enum(medical, MedicalGrade, "medical grade")
        self._traffic_violations = require_non_negative(traffic_violations, "traffic violations")
        self._total_wage = require_non_negative(total_wage, "total wage")
        if not isinstance(self._traffic_violations, int) or not isinstance(self._total_wage, int):
            raise ValidationError("Traffic violations and total wage must be whole numbers.")

    @property
    def role(self) -> Role:
        return Role.DRIVER

    @property
    def licence_number(self) -> str:
        return self._licence_number

    @property
    def licence_code(self) -> LicenceCode:
        return self._licence_code

    @property
    def distance(self) -> DriverDistance:
        return self._distance

    @property
    def medical(self) -> MedicalGrade:
        return self._medical

    @property
    def traffic_violations(self) -> int:
        return self._traffic_violations

    @property
    def total_wage(self) -> int:
        return self._total_wage

    def is_eligible(self, vehicle_type: VehicleType) -> bool:
        vehicle_type = require_enum(vehicle_type, VehicleType, "vehicle type")
        licence_types = {
            LicenceCode.A: {VehicleType.TRI_CYCLE},
            LicenceCode.B1: {VehicleType.TRI_CYCLE},
            LicenceCode.C1: {VehicleType.SHORT_DISTANCE},
            LicenceCode.C1E: {VehicleType.SHORT_DISTANCE},
            LicenceCode.C: {VehicleType.LONG_DISTANCE},
            LicenceCode.CE: {VehicleType.LONG_DISTANCE},
        }
        distance_types = {
            DriverDistance.SHORT: {VehicleType.TRI_CYCLE, VehicleType.SHORT_DISTANCE},
            DriverDistance.MEDIUM: {VehicleType.SHORT_DISTANCE},
            DriverDistance.LONG: set(VehicleType),
        }
        return (vehicle_type in licence_types[self._licence_code]
                and vehicle_type in distance_types[self._distance]
                and self._traffic_violations <= constants.MAX_VIOLATIONS
                and self._medical in {MedicalGrade.A, MedicalGrade.B})

    def add_violation(self) -> None:
        self._traffic_violations += 1

    def credit_wage(self, amount: int) -> None:
        require_positive(amount, "wage credit")
        if not isinstance(amount, int):
            raise ValidationError("Wage credit must be a whole number.")
        self._total_wage += amount

    def calculate_pay(self) -> int:
        return self._total_wage

    def describe(self) -> str:
        return (f"Driver with licence {self._licence_number} ({self._licence_code.value}), "
                f"{self._traffic_violations} traffic violation(s).")
