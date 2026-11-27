"""OWNER #4. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #4")
def test_fuel_log_only_for_en_route_trip():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_fuel_log_driver_must_match_trip():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_fuel_litres_cannot_exceed_capacity():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_total_cost_is_derived():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_maintenance_log_updates_vehicle_next_due():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_overdue_and_due_soon():
    """uses clock.set_fixed_now"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #4")
def test_polymorphic_cost_and_describe_over_mixed_logs():
    """TODO"""
    raise NotImplementedError
