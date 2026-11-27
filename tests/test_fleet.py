"""OWNER #2. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #2")
def test_plate_and_vin_normalised_and_validated():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_weight_and_capacity_must_be_positive():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_odometer_only_increases():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_assign_requires_valid_insurance():
    """IllegalStateError / not roadworthy"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_assign_blocked_by_overdue_maintenance():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_illegal_status_transitions_rejected():
    """e.g. release() when not in use"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_insurance_dates_and_policy_number():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #2")
def test_polymorphic_service_interval_and_range():
    """loop over all 3 vehicle types"""
    raise NotImplementedError
