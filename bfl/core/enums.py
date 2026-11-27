"""Every ENUM from tables.sql, plus Role and Action for access control."""
from __future__ import annotations

from enum import Enum

from .exceptions import ValidationError


class LabelEnum(Enum):
    """Enum that can be parsed from its value OR name, case-insensitively."""

    @classmethod
    def parse(cls, value):
        if isinstance(value, cls):
            return value
        text = str(value).strip().lower()
        for member in cls:
            if text in (str(member.value).lower(), member.name.lower()):
                return member
        allowed = [m.value for m in cls]
        raise ValidationError(f"Invalid {cls.__name__} {value!r}. Allowed: {allowed}")


class VehicleType(LabelEnum):
    LONG_DISTANCE = "long distance"
    SHORT_DISTANCE = "short distance"
    TRI_CYCLE = "tri-cycle"


class VehicleStatus(LabelEnum):
    AVAILABLE = "available"
    IN_USE = "in use"
    UNDER_MAINTENANCE = "under maintenance"


class LicenceCode(LabelEnum):
    A = "A"
    B1 = "B1"
    C1 = "C1"
    C1E = "C1E"
    C = "C"
    CE = "CE"


class DriverDistance(LabelEnum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class MedicalGrade(LabelEnum):
    A = "A"
    B = "B"
    C = "C"


class TripStatus(LabelEnum):
    PENDING = "pending"
    EN_ROUTE = "en route"
    COMPLETED = "completed"


class PaymentMethod(LabelEnum):
    CASH = "cash"
    CARD = "card"
    MOBILE_MONEY = "mobile money"


class PaymentStatus(LabelEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class AuditAction(LabelEnum):
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"


class Role(LabelEnum):
    """System roles. Every Staff subclass reports one; Customer is CUSTOMER."""
    DRIVER = "driver"
    FINANCE = "finance"
    HR = "hr"
    MECHANIC = "mechanic"
    AUDITOR = "auditor"
    CUSTOMER = "customer"
    ADMIN = "admin"


class Action(LabelEnum):
    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
