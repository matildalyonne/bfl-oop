"""Shared validators. Each returns the CLEANED value or raises ValidationError.
Use these inside setters/constructors so the rules stay identical across modules."""
from __future__ import annotations

import re
from datetime import date, datetime

from . import clock
from . import constants as C
from .enums import LabelEnum
from .exceptions import ValidationError


def require_non_empty(value, field: str = "value") -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} cannot be empty.")
    return value.strip()


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require_positive(value, field: str = "value"):
    if not _is_number(value) or value <= 0:
        raise ValidationError(f"{field} must be greater than 0.")
    return value


def require_non_negative(value, field: str = "value"):
    if not _is_number(value) or value < 0:
        raise ValidationError(f"{field} cannot be negative.")
    return value


def _require_pattern(value, pattern: str, field: str, hint: str, normalise=None) -> str:
    text = require_non_empty(value, field)
    if normalise:
        text = normalise(text)
    if not re.search(pattern, text):
        raise ValidationError(f"{field} is invalid ({hint}).")
    return text


def require_email(value, field: str = "email") -> str:
    return _require_pattern(value, C.EMAIL_RE, field, "expected name@domain.tld", str.lower)


def require_phone(value, field: str = "phone") -> str:
    return _require_pattern(value, C.PHONE_RE, field, "exactly 12 digits")


def require_plate(value, field: str = "number plate") -> str:
    return _require_pattern(value, C.PLATE_RE, field, "format AB123CD", str.upper)


def require_vin(value, field: str = "VIN") -> str:
    return _require_pattern(value, C.VIN_RE, field, "6 letters + 7 digits", str.upper)


def require_policy_number(value, field: str = "policy number") -> str:
    return _require_pattern(value, C.POLICY_RE, field, "5 letters + 4 digits", str.upper)


def require_licence_number(value, field: str = "licence number") -> str:
    return _require_pattern(value, C.LICENCE_RE, field, "exactly 8 digits")


def require_location(value, field: str = "location") -> str:
    return _require_pattern(value, C.LOCATION_RE, field, "expected 'Place, Area'")


def require_enum(value, enum_cls: type[LabelEnum], field: str = "value"):
    try:
        return enum_cls.parse(value)
    except ValidationError as exc:
        raise ValidationError(f"{field}: {exc}") from None


def require_date(value, field: str = "date") -> date:
    if isinstance(value, datetime) or not isinstance(value, date):
        raise ValidationError(f"{field} must be a date.")
    return value


def require_not_future(value: date, field: str = "date") -> date:
    require_date(value, field)
    if value > clock.today():
        raise ValidationError(f"{field} cannot be in the future.")
    return value


def require_min_age(dob: date, on_date: date, min_age: int = C.MIN_AGE) -> None:
    require_date(dob, "date of birth")
    require_date(on_date, "date")
    years = on_date.year - dob.year - ((on_date.month, on_date.day) < (dob.month, dob.day))
    if on_date <= dob or years < min_age:
        raise ValidationError(f"Must be at least {min_age} years old on {on_date}.")
