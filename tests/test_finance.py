"""OWNER #5. Replace each skip with a real test. Keep the test names (they map to the rubric)."""
"""OWNER #5 - customers, pricing, payments. Trip/Vehicle are faked so these tests run alone."""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from bfl.core import clock
from bfl.core.base import Entity
from bfl.core.enums import (
    AuditAction,
    PaymentMethod,
    PaymentStatus,
    TripStatus,
    VehicleStatus,
    VehicleType,
)
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.customers import Customer
from bfl.finance import (
    CardPayment,
    CashPayment,
    LongDistancePricing,
    MobileMoneyPayment,
    Payment,
    PaymentService,
    ShortDistancePricing,
    TriCyclePricing,
    pricing_for,
)


# --- fakes for other owners' classes ------------------------------------------------------
class FakeVehicle(Entity):
    _id_scope = "vehicle"

    def __init__(self, vehicle_type=VehicleType.LONG_DISTANCE,
                 status=VehicleStatus.AVAILABLE, max_weight=10_000):
        super().__init__()
        self.vehicle_type = vehicle_type
        self.status = status
        self.max_weight = max_weight

    def can_carry(self, weight_kg):
        return weight_kg <= self.max_weight


class FakeTrip(Entity):
    _id_scope = "trip"

    def __init__(self, vehicle=None, distance_km=500, weight_kg=2000,
                 status=TripStatus.COMPLETED):
        super().__init__()
        self.vehicle = vehicle or FakeVehicle()
        self.route = SimpleNamespace(distance_km=distance_km)
        self.cargo_weight_kg = weight_kg
        self.status = status


def make_customer(**overrides):
    data = {"name": "Acme Ltd", "location": "Kampala, Central", "phone": "256700123456",
            "email": "Info@Acme.com", "nature_of_company": "Wholesale grain"}
    data.update(overrides)
    return Customer(**data)


# 500 km x 20 units (2000 kg) x 50 = 500,000 UGX for a long-distance truck
PRICE = 500_000


# --- customer -----------------------------------------------------------------------------
def test_customer_validation():
    c = make_customer()
    assert c.id == 1 and c.email == "info@acme.com"
    assert "Acme Ltd" in c.describe()
    for bad in ({"name": "  "}, {"nature_of_company": ""}, {"location": "Kampala"},
                {"phone": "12345"}, {"phone": "25670012345a"}, {"email": "not-an-email"}):
        with pytest.raises(ValidationError):
            make_customer(**bad)
    with pytest.raises(ValidationError):
        c.phone = "123"
    assert c.phone == "256700123456"  # failed setter left the value untouched
    assert make_customer().id == 2     # the rejected customers used up no ids


def test_customer_setter_publishes_update_and_round_trips():
    seen = []
    events.subscribe(seen.append)
    c = make_customer()
    c.name = "Acme Group"
    assert [(e.action, e.table, e.record_id) for e in seen] == [(AuditAction.UPDATE, "customer", 1)]
    copy = Customer.from_dict(c.to_dict())
    assert copy == c and copy.name == "Acme Group" and copy.phone == c.phone
    with pytest.raises(ValidationError):
        Customer.from_dict({"name": "x"})


# --- pricing ------------------------------------------------------------------------------
def test_pricing_strategy_differs_per_vehicle_type():
    prices = {
        VehicleType.LONG_DISTANCE: pricing_for(VehicleType.LONG_DISTANCE).calculate(500, 2000),
        VehicleType.SHORT_DISTANCE: pricing_for(VehicleType.SHORT_DISTANCE).calculate(500, 2000),
        VehicleType.TRI_CYCLE: pricing_for(VehicleType.TRI_CYCLE).calculate(500, 2000),
    }
    assert prices == {VehicleType.LONG_DISTANCE: 500_000,
                      VehicleType.SHORT_DISTANCE: 400_000,
                      VehicleType.TRI_CYCLE: 250_000}
    assert isinstance(pricing_for(VehicleType.LONG_DISTANCE), LongDistancePricing)
    assert isinstance(pricing_for(VehicleType.SHORT_DISTANCE), ShortDistancePricing)
    assert isinstance(pricing_for(VehicleType.TRI_CYCLE), TriCyclePricing)
    # minimum charge, partial weight unit rounds up, integers only
    assert LongDistancePricing().calculate(1, 1) == 200_000
    assert TriCyclePricing().calculate(1, 1) == 10_000
    assert ShortDistancePricing().calculate(5_000, 101) == 5_000 * 2 * 40
    for bad in ((0, 100), (100, 0), (10.5, 100), (100, -5)):
        with pytest.raises(ValidationError):
            LongDistancePricing().calculate(*bad)


# --- payments -----------------------------------------------------------------------------
def test_overpayment_rejected():
    svc, trip = PaymentService(), FakeTrip()
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, PRICE + 1)
    svc.pay(trip, PaymentMethod.CASH, 400_000)
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, 100_001)  # only 100,000 left
    assert svc.total_paid(trip) == 400_000 and len(svc.payments) == 1


def test_balance_due_after_partial_payments():
    svc, trip = PaymentService(), FakeTrip()
    assert svc.quote(trip) == PRICE and svc.settlement_status(trip) == "unpaid"
    svc.pay(trip, PaymentMethod.CASH, 200_000)
    assert svc.balance_due(trip) == 300_000 and svc.settlement_status(trip) == "partial"
    svc.pay(trip, PaymentMethod.MOBILE_MONEY, 300_000, msisdn="256700111222")
    assert svc.balance_due(trip) == 0 and svc.settlement_status(trip) == "paid"
    assert svc.outstanding([trip]) == []
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, 1)  # nothing left to pay


def test_failed_payment_does_not_reduce_balance():
    svc, trip = PaymentService(), FakeTrip()
    declined = svc.pay(trip, PaymentMethod.CARD, 100_000, card_last4="0000")
    assert declined.status is PaymentStatus.FAILED
    assert svc.total_paid(trip) == 0 and svc.balance_due(trip) == PRICE
    assert svc.failed() == [declined]
    ok = svc.pay(trip, PaymentMethod.CARD, 100_000, card_last4="4242")
    assert ok.status is PaymentStatus.COMPLETED and svc.balance_due(trip) == 400_000
    assert svc.outstanding([trip]) == [trip]


def test_payment_cannot_be_processed_twice():
    pay = CashPayment(trip=FakeTrip(), amount=1_000)
    assert pay.status is PaymentStatus.PENDING
    pay.process()
    assert pay.status is PaymentStatus.COMPLETED
    with pytest.raises(IllegalStateError):
        pay.process()
    with pytest.raises(AttributeError):
        pay.status = PaymentStatus.PENDING  # read-only
    failed = CardPayment(trip=FakeTrip(), amount=1_000, card_last4="0000")
    failed.process()
    with pytest.raises(IllegalStateError):
        failed.process()


def test_polymorphic_fee_over_all_payment_methods():
    trip = FakeTrip()
    mixed: list[Payment] = [
        CashPayment(trip=trip, amount=100_000),
        CardPayment(trip=trip, amount=100_000, card_last4="1234"),
        MobileMoneyPayment(trip=trip, amount=100_000, msisdn="256700123456"),
    ]
    assert [p.fee() for p in mixed] == [0, 2_000, 1_000]
    assert [p.net_amount() for p in mixed] == [100_000, 98_000, 99_000]
    assert [p.method for p in mixed] == [PaymentMethod.CASH, PaymentMethod.CARD,
                                         PaymentMethod.MOBILE_MONEY]
    assert all(p.describe() for p in mixed)
    # mobile money tiers
    tiers = [MobileMoneyPayment(trip=trip, amount=a, msisdn="256700123456").fee()
             for a in (4_999, 5_000, 100_000, 100_001)]
    assert tiers == [0, 50, 1_000, 1_000]


def test_each_method_validates_differently():
    trip = FakeTrip()
    with pytest.raises(ValidationError):
        CashPayment(trip=trip, amount=5_000_001)
    for bad in ("12", "12345", "12a4", None):
        with pytest.raises(ValidationError):
            CardPayment(trip=trip, amount=1_000, card_last4=bad)
    with pytest.raises(ValidationError):
        MobileMoneyPayment(trip=trip, amount=1_000, msisdn="0700123456")
    for bad in (0, -5, 10.5, True):
        with pytest.raises(ValidationError):
            CashPayment(trip=trip, amount=bad)
    with pytest.raises(ValidationError):
        CashPayment(trip=trip, amount=1_000, pay_date=clock.today() + timedelta(days=1))
    with pytest.raises(ValidationError):
        CashPayment(trip=None, amount=1_000)


def test_payments_only_for_completed_trips_and_bad_details():
    svc = PaymentService()
    pending = FakeTrip(status=TripStatus.PENDING)
    with pytest.raises(IllegalStateError):
        svc.pay(pending, PaymentMethod.CASH, 1_000)
    done = FakeTrip()
    with pytest.raises(ValidationError):
        svc.pay(done, PaymentMethod.CARD, 1_000)  # card_last4 missing
    with pytest.raises(ValidationError):
        svc.pay(done, "bitcoin", 1_000)


def test_service_publishes_audit_events_and_payment_round_trips():
    seen = []
    events.subscribe(seen.append)
    svc, trip = PaymentService(), FakeTrip()
    p = svc.pay(trip, PaymentMethod.CARD, 50_000, card_last4="4242")
    assert [(e.action, e.table) for e in seen] == [(AuditAction.INSERT, "payment"),
                                                   (AuditAction.UPDATE, "payment")]
    data = p.to_dict()
    assert data["trip_id"] == trip.id and data["method"] == "card" and data["status"] == "completed"
    copy = Payment.from_dict(data, trip=trip)
    assert isinstance(copy, CardPayment) and copy == p
    assert copy.status is PaymentStatus.COMPLETED and copy.card_last4 == "4242"
    assert copy.pay_date == date.fromisoformat(data["pay_date"])
    with pytest.raises(ValidationError):
        Payment.from_dict({"method": "card", "amount": 100}, trip=trip)


def test_fine_for_editing_or_deleting_en_route_trip():
    svc = PaymentService()
    assert svc.fine_for_modification(FakeTrip(status=TripStatus.EN_ROUTE)) == 50_000
    small = FakeTrip(vehicle=FakeVehicle(VehicleType.TRI_CYCLE), distance_km=10, weight_kg=100,
                     status=TripStatus.EN_ROUTE)
    assert svc.fine_for_modification(small) == 20_000  # minimum fine
    assert svc.fine_for_modification(FakeTrip(status=TripStatus.PENDING)) == 0
    assert svc.fine_for_modification(FakeTrip(status=TripStatus.COMPLETED)) == 0


def test_only_available_trucks_are_offered():
    svc = PaymentService()
    free = FakeVehicle()
    busy = FakeVehicle(status=VehicleStatus.IN_USE)
    workshop = FakeVehicle(status=VehicleStatus.UNDER_MAINTENANCE)
    small = FakeVehicle(max_weight=500)
    assert svc.offer_vehicles([free, busy, workshop, small], 1_000) == [free]
    with pytest.raises(ValidationError):
        svc.offer_vehicles([free], 0)
   
