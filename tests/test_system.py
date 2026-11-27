"""OWNER #6. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #6")
def test_audit_entries_are_immutable():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_audit_log_cannot_be_updated_or_deleted():
    """IllegalStateError"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_audit_records_events_from_other_modules():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_access_control_matrix():
    """driver/mechanic/finance/auditor/customer"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_company_enforces_uniqueness():
    """email, phone, plate, VIN"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_json_round_trip_keeps_ids_and_revalidates():
    """TODO"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_polymorphic_reports_all_generate():
    """loop over list[Report]"""
    raise NotImplementedError
