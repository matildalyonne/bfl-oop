"""OWNER #6. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
import pytest


@pytest.mark.skip(reason="TODO owner #6")
def test_full_demo_story():
    """follow docs/demo_script.md happy path end to end"""
    raise NotImplementedError


@pytest.mark.skip(reason="TODO owner #6")
def test_each_failure_path_in_demo_script():
    """every illegal case raises the right BFLError"""
    raise NotImplementedError
