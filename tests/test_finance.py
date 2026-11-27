"""OWNER #5. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #5")
def test_customer_validation():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_pricing_strategy_differs_per_vehicle_type():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_overpayment_rejected():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_balance_due_after_partial_payments():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_failed_payment_does_not_reduce_balance():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_payment_cannot_be_processed_twice():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #5")
def test_polymorphic_fee_over_all_payment_methods():
    """TODO"""
    raise NotImplementedError
