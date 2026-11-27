import pytest

from bfl.core import clock
from bfl.core.base import Entity
from bfl.core.events import events


@pytest.fixture(autouse=True)
def clean_state():
    """Every test starts with fresh ids, real clock, and no event subscribers."""
    Entity.reset_ids()
    clock.reset()
    events.clear()
    yield
    Entity.reset_ids()
    clock.reset()
    events.clear()
