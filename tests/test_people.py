"""Tests for the People module."""
from datetime import date, datetime

import pytest

from bfl.core import clock
from bfl.core.constants import MAX_VIOLATIONS
from bfl.core.enums import DriverDistance, LicenceCode, MedicalGrade, VehicleType
from bfl.core.exceptions import ValidationError
from bfl.people import Driver, FinanceStaff, HRStaff, Mechanic


@pytest.fixture(autouse=True)
def fixed_clock():
    clock.set_fixed_now(datetime(2026, 11, 29, 12, 0))
    yield
    clock.reset()


def staff_kwargs(**extra):
    values = dict(first_name=" Caleb ", last_name="Kironde", email="CALEB@example.com",
                  phone="256700123456", address="Mukono", date_of_appointment=date(2020, 1, 1),
                  dob=date(1990, 1, 1))
    values.update(extra)
    return values


def driver(**extra):
    values = dict(licence_number="12345678", licence_code=LicenceCode.C,
                  distance=DriverDistance.LONG, medical=MedicalGrade.A)
    values.update(extra)
    common = staff_kwargs()
    for key in list(extra):
        if key in common:
            common[key] = extra[key]
            values.pop(key, None)
    values.update({k: v for k, v in extra.items() if k not in common})
    return Driver(**common, **values)


def mechanic(**extra):
    values = {"branch": "Mukono", "salary": 300_000}
    values.update(extra)
    return Mechanic(**staff_kwargs(), **values)


def test_staff_must_be_18_at_appointment():
    with pytest.raises(ValidationError):
        driver(**{"dob": date(2005, 1, 1), "date_of_appointment": date(2020, 1, 1)})


def test_appointment_cannot_be_in_future():
    with pytest.raises(ValidationError):
        driver(date_of_appointment=date(2027, 1, 1))


def test_dob_is_read_only():
    person = driver()
    with pytest.raises(AttributeError):
        person.dob = date(1991, 1, 1)


def test_email_is_lowercased_and_phone_validated():
    person = driver()
    assert person.email == "caleb@example.com"
    with pytest.raises(ValidationError):
        person.phone = "12345"


def test_driver_wage_only_increases_via_credit_wage():
    person = driver()
    with pytest.raises(AttributeError):
        person.total_wage = 100
    with pytest.raises(ValidationError):
        person.credit_wage(0)
    person.credit_wage(50_000)
    assert person.total_wage == 50_000


def test_violations_never_decrease():
    person = driver()
    with pytest.raises(AttributeError):
        person.traffic_violations = 0
    person.add_violation()
    assert person.traffic_violations == 1


def test_licence_number_must_be_8_digits():
    with pytest.raises(ValidationError):
        driver(licence_number="1234")


def test_is_eligible_blocks_too_many_violations():
    person = driver(traffic_violations=MAX_VIOLATIONS + 1)
    assert not person.is_eligible(VehicleType.LONG_DISTANCE)


def test_nondriving_salary_minimum():
    with pytest.raises(ValidationError):
        mechanic(salary=199_999)
    person = mechanic()
    with pytest.raises(ValidationError):
        person.salary = 100_000


def test_polymorphic_calculate_pay_over_mixed_staff():
    driver_person = driver(total_wage=250_000)
    mechanic_person = mechanic()
    finance_person = FinanceStaff(**staff_kwargs(), branch="Kampala", salary=400_000)
    mechanic_person.record_job()
    assert [p.calculate_pay() for p in (driver_person, mechanic_person, finance_person)] == [250_000, 310_000, 400_000]
    assert len({p.describe() for p in (driver_person, mechanic_person, finance_person)}) == 3
