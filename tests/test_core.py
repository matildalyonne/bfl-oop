from datetime import date, datetime

import pytest

from bfl.core import clock
from bfl.core import validators as v
from bfl.core.base import Describable, Entity
from bfl.core.enums import AuditAction, VehicleType
from bfl.core.events import events
from bfl.core.exceptions import ValidationError


class Thing(Entity, Describable):
    _id_scope = "thing"

    def describe(self) -> str:
        return "thing"


class OtherThing(Thing):
    pass


def test_ids_increment_and_share_scope_in_hierarchy():
    a, b, c = Thing(), Thing(), OtherThing()
    assert (a.id, b.id, c.id) == (1, 2, 3)


def test_explicit_id_moves_counter_forward():
    Thing(entity_id=10)
    assert Thing().id == 11


def test_equality_by_scope_and_id():
    assert Thing(entity_id=1) == Thing(entity_id=1)
    assert Thing(entity_id=1) != Thing(entity_id=2)


def test_enum_parse_accepts_value_name_and_enum():
    assert VehicleType.parse("Long Distance") is VehicleType.LONG_DISTANCE
    assert VehicleType.parse("TRI_CYCLE") is VehicleType.TRI_CYCLE
    assert VehicleType.parse(VehicleType.TRI_CYCLE) is VehicleType.TRI_CYCLE
    with pytest.raises(ValidationError):
        VehicleType.parse("plane")


@pytest.mark.parametrize("fn,good,bad", [
    (v.require_email, "A@b.com", "not-an-email"),
    (v.require_phone, "256700123456", "0700123456"),
    (v.require_plate, "ab123cd", "ABC123"),
    (v.require_vin, "abcdef1234567", "123"),
    (v.require_policy_number, "abcde1234", "ABCD123"),
    (v.require_licence_number, "12345678", "1234"),
    (v.require_location, "Kampala, Central", "Kampala"),
])
def test_pattern_validators(fn, good, bad):
    assert fn(good)
    with pytest.raises(ValidationError):
        fn(bad)


def test_validators_normalise():
    assert v.require_email("A@B.COM") == "a@b.com"
    assert v.require_plate(" ab123cd ") == "AB123CD"


def test_number_validators():
    assert v.require_positive(5) == 5
    with pytest.raises(ValidationError):
        v.require_positive(0)
    with pytest.raises(ValidationError):
        v.require_positive(True)
    with pytest.raises(ValidationError):
        v.require_non_negative(-1)
    with pytest.raises(ValidationError):
        v.require_non_empty("   ")


def test_min_age():
    v.require_min_age(date(2000, 1, 1), date(2020, 1, 1))
    with pytest.raises(ValidationError):
        v.require_min_age(date(2010, 1, 1), date(2020, 1, 1))
    with pytest.raises(ValidationError):
        v.require_min_age(date(2000, 1, 1), date(2000, 1, 1))


def test_clock_can_be_frozen():
    clock.set_fixed_now(datetime(2026, 12, 1, 9, 0))
    assert clock.today() == date(2026, 12, 1)
    with pytest.raises(ValidationError):
        v.require_not_future(date(2026, 12, 2))
    clock.reset()


def test_event_bus_delivers_events():
    seen = []
    events.subscribe(seen.append)
    ev = events.publish("insert", "trip", 7, user_id=3)
    assert seen == [ev]
    assert ev.action is AuditAction.INSERT and ev.record_id == 7
