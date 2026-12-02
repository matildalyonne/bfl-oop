"""OWNER #5 - customers, pricing, payments. Uses the real Trip / Vehicle / Route / Driver classes."""
from datetime import date, datetime, timedelta

import pytest

from bfl.core import clock
from bfl.core.enums import (
    AuditAction,
    DriverDistance,
    LicenceCode,
    MedicalGrade,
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
from bfl.fleet import Insurance, LongDistanceTruck, ShortDistanceTruck, TriCycle
from bfl.people import Driver
from bfl.trips import Route, Trip

NOW = datetime(2026, 12, 2, 12, 0)
START = NOW - timedelta(hours=10)
FINISH = NOW - timedelta(hours=1)

# 500 km x 20 weight units (2000 kg) x 50 = 500,000 UGX for a long-distance truck
PRICE = 500_000


@pytest.fixture(autouse=True)
def fixed_clock():
    clock.set_fixed_now(NOW)
    yield
    clock.reset()


# --- factories (real objects, no mocks) ---------------------------------------------------
def make_customer(**extra):
    values = {"name": "Acme Ltd", "location": "Kampala, Central", "phone": "256700123456",
              "email": "Info@Acme.com", "nature_of_company": "Wholesale grain"}
    values.update(extra)
    return Customer(**values)


def make_route(distance_km=500):
    return Route(name="Kampala - Gulu", distance_km=distance_km, stop_overs=2,
                 inspection_point="Karuma")


def make_vehicle(cls=LongDistanceTruck, plate="AB123CD", max_weight=5000):
    vehicle = cls(number_plate=plate, brand="Volvo", model="FH", vin="ABCDEF1234567",
                  year=2022, color="White", max_weight=max_weight, fuel_capacity=100,
                  odometer=1000)
    Insurance(vehicle=vehicle, insurer="Jubilee", policy_number="ABCDE1234",
              start_date=clock.today() - timedelta(days=1),
              end_date=clock.today() + timedelta(days=365), premium_amount=500_000)
    return vehicle


def make_driver():
    return Driver(first_name="Joan", last_name="Okello", email="driver@example.com",
                  phone="256700333444", address="Lira", date_of_appointment=date(2020, 1, 1),
                  dob=date(1990, 1, 1), licence_number="12345678", licence_code=LicenceCode.C,
                  distance=DriverDistance.LONG, medical=MedicalGrade.A, traffic_violations=0)


def make_trip(vehicle=None, distance_km=500, weight_kg=2000, status=TripStatus.COMPLETED):
    """A real Trip moved to the wanted status through its own start()/complete()."""
    trip = Trip(customer=make_customer(), route=make_route(distance_km),
                vehicle=vehicle or make_vehicle(), driver=make_driver(),
                start_location="Kampala, Central", finish_location="Gulu, Northern",
                cargo_weight_kg=weight_kg, start_time=START)
    if status is not TripStatus.PENDING:
        trip.start()
    if status is TripStatus.COMPLETED:
        trip.complete(FINISH, 1600)
    return trip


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


def test_quote_uses_the_vehicle_type_of_the_trip():
    svc = PaymentService()
    assert svc.quote(make_trip()) == 500_000
    assert svc.quote(make_trip(vehicle=make_vehicle(ShortDistanceTruck))) == 400_000
    assert svc.quote(make_trip(vehicle=make_vehicle(TriCycle), weight_kg=2000)) == 250_000


# --- payments -----------------------------------------------------------------------------
def test_overpayment_rejected():
    svc, trip = PaymentService(), make_trip()
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, PRICE + 1)
    svc.pay(trip, PaymentMethod.CASH, 400_000)
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, 100_001)  # only 100,000 left
    assert svc.total_paid(trip) == 400_000 and len(svc.payments) == 1


def test_balance_due_after_partial_payments():
    svc, trip = PaymentService(), make_trip()
    assert svc.quote(trip) == PRICE and svc.settlement_status(trip) == "unpaid"
    svc.pay(trip, PaymentMethod.CASH, 200_000)
    assert svc.balance_due(trip) == 300_000 and svc.settlement_status(trip) == "partial"
    svc.pay(trip, PaymentMethod.MOBILE_MONEY, 300_000, msisdn="256700111222")
    assert svc.balance_due(trip) == 0 and svc.settlement_status(trip) == "paid"
    assert svc.outstanding([trip]) == []
    with pytest.raises(ValidationError):
        svc.pay(trip, PaymentMethod.CASH, 1)  # nothing left to pay


def test_failed_payment_does_not_reduce_balance():
    svc, trip = PaymentService(), make_trip()
    declined = svc.pay(trip, PaymentMethod.CARD, 100_000, card_last4="0000")
    assert declined.status is PaymentStatus.FAILED
    assert svc.total_paid(trip) == 0 and svc.balance_due(trip) == PRICE
    assert svc.failed() == [declined]
    ok = svc.pay(trip, PaymentMethod.CARD, 100_000, card_last4="4242")
    assert ok.status is PaymentStatus.COMPLETED and svc.balance_due(trip) == 400_000
    assert svc.outstanding([trip]) == [trip]


def test_payment_cannot_be_processed_twice():
    pay = CashPayment(trip=make_trip(), amount=1_000)
    assert pay.status is PaymentStatus.PENDING
    pay.process()
    assert pay.status is PaymentStatus.COMPLETED
    with pytest.raises(IllegalStateError):
        pay.process()
    with pytest.raises(AttributeError):
        pay.status = PaymentStatus.PENDING  # read-only
    failed = CardPayment(trip=make_trip(), amount=1_000, card_last4="0000")
    failed.process()
    with pytest.raises(IllegalStateError):
        failed.process()


def test_polymorphic_fee_over_all_payment_methods():
    trip = make_trip()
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
    trip = make_trip()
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
    for status in (TripStatus.PENDING, TripStatus.EN_ROUTE):
        with pytest.raises(IllegalStateError):
            svc.pay(make_trip(status=status), PaymentMethod.CASH, 1_000)
    done = make_trip()
    with pytest.raises(ValidationError):
        svc.pay(done, PaymentMethod.CARD, 1_000)  # card_last4 missing
    with pytest.raises(ValidationError):
        svc.pay(done, "bitcoin", 1_000)


def test_service_publishes_audit_events_and_payment_round_trips():
    seen = []
    events.subscribe(seen.append)
    svc, trip = PaymentService(), make_trip()
    seen.clear()  # ignore the trip's own audit events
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
    assert svc.fine_for_modification(make_trip(status=TripStatus.EN_ROUTE)) == 50_000
    small = make_trip(vehicle=make_vehicle(TriCycle), distance_km=10, weight_kg=100,
                      status=TripStatus.EN_ROUTE)
    assert svc.fine_for_modification(small) == 20_000  # minimum fine
    assert svc.fine_for_modification(make_trip(status=TripStatus.PENDING)) == 0
    assert svc.fine_for_modification(make_trip(status=TripStatus.COMPLETED)) == 0


def test_only_available_trucks_are_offered():
    svc = PaymentService()
    free = make_vehicle()
    busy = make_vehicle(plate="BC234DE")
    busy.assign()
    workshop = make_vehicle(plate="CD345EF")
    workshop.send_to_maintenance()
    small = make_vehicle(TriCycle, plate="DE456FG", max_weight=500)
    assert busy.status is VehicleStatus.IN_USE
    assert workshop.status is VehicleStatus.UNDER_MAINTENANCE
    assert svc.offer_vehicles([free, busy, workshop, small], 1_000) == [free]
    with pytest.raises(ValidationError):
        svc.offer_vehicles([free], 0)