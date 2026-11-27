"""OWNER #1. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #1")
def test_staff_must_be_18_at_appointment():
    """appointment before 18th birthday -> ValidationError"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_appointment_cannot_be_in_future():
    """use clock.set_fixed_now"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_dob_is_read_only():
    """assigning staff.dob raises AttributeError"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_email_is_lowercased_and_phone_validated():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_driver_wage_only_increases_via_credit_wage():
    """no setter; credit_wage(<=0) rejected"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_violations_never_decrease():
    """only add_violation exists"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_licence_number_must_be_8_digits():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_is_eligible_blocks_too_many_violations():
    """uses constants.MAX_VIOLATIONS"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_nondriving_salary_minimum():
    """salary < 200000 rejected"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #1")
def test_polymorphic_calculate_pay_over_mixed_staff():
    """list of Driver/Mechanic/Finance -> all answer calculate_pay()"""
    raise NotImplementedError
