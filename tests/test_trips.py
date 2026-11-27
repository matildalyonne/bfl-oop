"""OWNER #3. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #3")
def test_trip_state_machine_forward_only():
    """pending->en route->completed"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_completed_trip_cannot_change():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_finish_must_be_after_start_and_not_future():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_odometer_finish_must_exceed_start():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_cargo_cannot_exceed_vehicle_max_weight():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_scheduler_blocks_double_booking_vehicle_or_driver():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_scheduler_rejects_ineligible_driver():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #3")
def test_complete_trip_credits_driver_wage():
    """TODO"""
    raise NotImplementedError
