"""OWNER #3. Tests for the trips module (Route, Trip, TripScheduler).

The first eight test names map to the rubric and are kept as given; the rest cover the remaining
rules, the audit events, persistence and compatibility with core / people / fleet / customers.
"""
from datetime import date, datetime, timedelta

import pytest

from bfl.core import clock, constants
from bfl.core.base import Describable
from bfl.core.enums import (
    AuditAction,
    DriverDistance,
    LicenceCode,
    MedicalGrade,
    TripStatus,
    VehicleStatus,
)
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.customers import Customer
from bfl.fleet import Insurance, LongDistanceTruck, ShortDistanceTruck, TriCycle
from bfl.people import Driver
from bfl.trips import Route, Trip, TripScheduler

NOW = datetime(2026, 12, 2, 12, 0)
START = NOW - timedelta(hours=10)      # planned start, safely in the past
FINISH = NOW - timedelta(hours=1)      # a valid finish time


@pytest.fixture(autouse=True)
def fixed_clock():
    clock.set_fixed_now(NOW)
    yield
    clock.reset()


# --- factories (real objects from core / people / fleet / customers, no mocks) --------------
def make_customer(**extra):
    values = {"name": "Nile Grain Ltd", "location": "Kampala, Central", "phone": "256700111222",
              "email": "orders@nilegrain.example", "nature_of_company": "Wholesale grain"}
    values.update(extra)
    return Customer(**values)


def make_route(**extra):
    values = {"name": "Kampala - Gulu", "distance_km": 340, "stop_overs": 2,
              "inspection_point": "Karuma"}
    values.update(extra)
    return Route(**values)


def make_vehicle(cls=LongDistanceTruck, plate="AB123CD", insured=True, **extra):
    values = {"number_plate": plate, "brand": "Volvo", "model": "FH", "vin": "ABCDEF1234567",
              "year": 2022, "color": "White", "max_weight": 5000, "fuel_capacity": 100,
              "odometer": 1000}
    values.update(extra)
    vehicle = cls(**values)
    if insured:
        Insurance(vehicle=vehicle, insurer="Jubilee", policy_number="ABCDE1234",
                  start_date=clock.today() - timedelta(days=1),
                  end_date=clock.today() + timedelta(days=365), premium_amount=500_000)
    return vehicle


def make_driver(licence=LicenceCode.C, distance=DriverDistance.LONG, medical=MedicalGrade.A,
                violations=0, email="driver@example.com", phone="256700333444"):
    return Driver(first_name="Joan", last_name="Okello", email=email, phone=phone,
                  address="Lira", date_of_appointment=date(2020, 1, 1), dob=date(1990, 1, 1),
                  licence_number="12345678", licence_code=licence, distance=distance,
                  medical=medical, traffic_violations=violations)


def book(scheduler, vehicle=None, driver=None, **extra):
    """Schedule a trip with sensible defaults; keyword arguments override them."""
    values = {"customer": make_customer(), "route": make_route(),
              "vehicle": vehicle or make_vehicle(), "driver": driver or make_driver(),
              "start_location": "Kampala, Central", "finish_location": "Gulu, Northern",
              "cargo_weight_kg": 2000, "start_time": START}
    values.update(extra)
    return scheduler.schedule(**values)


def build_trip(**extra):
    """A bare Trip (not tracked by any scheduler), for single-object rules."""
    values = {"customer": make_customer(), "route": make_route(), "vehicle": make_vehicle(),
              "driver": make_driver(), "start_location": "Kampala, Central",
              "finish_location": "Gulu, Northern", "cargo_weight_kg": 2000, "start_time": START}
    values.update(extra)
    return Trip(**values)


def capture_events():
    seen = []
    events.subscribe(seen.append)
    return seen


# ==========================================================================================
# Rubric tests (names kept)
# ==========================================================================================
def test_trip_state_machine_forward_only():
    """pending->en route->completed"""
    trip = build_trip()
    assert trip.status is TripStatus.PENDING
    with pytest.raises(IllegalStateError):          # cannot finish what has not started
        trip.complete(FINISH, 1200)
    trip.start()
    assert trip.status is TripStatus.EN_ROUTE
    with pytest.raises(IllegalStateError):          # cannot start twice
        trip.start()
    trip.complete(FINISH, 1200)
    assert trip.status is TripStatus.COMPLETED
    with pytest.raises(IllegalStateError):          # nothing goes backwards
        trip.start()
    with pytest.raises(IllegalStateError):
        trip.complete(FINISH, 1300)


def test_completed_trip_cannot_change():
    trip = build_trip()
    trip.start()
    trip.complete(FINISH, 1200)
    snapshot = trip.to_dict()
    with pytest.raises(IllegalStateError):
        trip.start_location = "Mbale, Eastern"
    with pytest.raises(IllegalStateError):
        trip.finish_location = "Mbale, Eastern"
    with pytest.raises(IllegalStateError):
        trip.cargo_weight_kg = 10
    for read_only in ("status", "odometer_start", "odometer_finish", "finish_time", "distance_km",
                      "vehicle", "driver", "customer", "route"):
        with pytest.raises(AttributeError):
            setattr(trip, read_only, None)
    assert trip.to_dict() == snapshot


def test_finish_must_be_after_start_and_not_future():
    trip = build_trip()
    trip.start()
    for bad in (START, START - timedelta(minutes=1), NOW + timedelta(seconds=1)):
        with pytest.raises(ValidationError):
            trip.complete(bad, 1200)
    with pytest.raises(ValidationError):
        trip.complete("yesterday", 1200)
    # a refused completion changes nothing: trip still en route, vehicle still in use
    assert trip.status is TripStatus.EN_ROUTE
    assert trip.finish_time is None
    assert trip.vehicle.status is VehicleStatus.IN_USE
    trip.complete(NOW, 1200)                         # "now" itself is allowed
    assert trip.finish_time == NOW


def test_odometer_finish_must_exceed_start():
    trip = build_trip()
    trip.start()
    assert trip.odometer_start == 1000
    for bad in (1000, 999, -5, 1200.5, "1200", True):
        with pytest.raises(ValidationError):
            trip.complete(FINISH, bad)
    assert trip.status is TripStatus.EN_ROUTE
    assert trip.vehicle.odometer == 1000
    trip.complete(FINISH, 1001)
    assert trip.distance_km == 1


def test_cargo_cannot_exceed_vehicle_max_weight():
    vehicle = make_vehicle(max_weight=5000)
    assert build_trip(vehicle=vehicle, cargo_weight_kg=5000).cargo_weight_kg == 5000
    for bad in (5001, 0, -1, 2.5, "heavy", None):
        with pytest.raises(ValidationError):
            build_trip(vehicle=vehicle, cargo_weight_kg=bad)
    trip = build_trip(vehicle=vehicle, cargo_weight_kg=100)
    with pytest.raises(ValidationError):             # the same rule holds when editing
        trip.cargo_weight_kg = 5001
    assert trip.cargo_weight_kg == 100
    trip.cargo_weight_kg = 4000
    assert trip.cargo_weight_kg == 4000


def test_scheduler_blocks_double_booking_vehicle_or_driver():
    scheduler = TripScheduler()
    truck, other_truck = make_vehicle(), make_vehicle(plate="CD456EF")
    driver, other_driver = make_driver(), make_driver(email="b@example.com", phone="256700555666")
    first = book(scheduler, truck, driver)
    assert not scheduler.has_conflict(truck, driver)      # pending trips do not block
    scheduler.start_trip(first)
    assert scheduler.has_conflict(truck, other_driver)    # vehicle busy
    assert scheduler.has_conflict(other_truck, driver)    # driver busy
    assert not scheduler.has_conflict(other_truck, other_driver)
    with pytest.raises(IllegalStateError):                # same vehicle, free driver
        book(scheduler, truck, other_driver)
    with pytest.raises(IllegalStateError):                # same driver, free vehicle
        book(scheduler, other_truck, driver)
    assert len(scheduler.trips) == 1
    scheduler.complete_trip(first, FINISH, 1200)          # once finished, both are free again
    assert not scheduler.has_conflict(truck, driver)
    assert book(scheduler, truck, driver).status is TripStatus.PENDING


def test_scheduler_rejects_ineligible_driver():
    scheduler = TripScheduler()
    truck = make_vehicle()
    wrong_licence = make_driver(licence=LicenceCode.A, distance=DriverDistance.LONG)
    wrong_distance = make_driver(distance=DriverDistance.SHORT)
    too_many_violations = make_driver(violations=constants.MAX_VIOLATIONS + 1)
    bad_medical = make_driver(medical=MedicalGrade.C)
    for driver in (wrong_licence, wrong_distance, too_many_violations, bad_medical):
        with pytest.raises(IllegalStateError):
            book(scheduler, truck, driver)
    assert scheduler.trips == ()
    assert book(scheduler, truck, make_driver()).driver.is_eligible(truck.vehicle_type)


def test_complete_trip_credits_driver_wage():
    scheduler = TripScheduler()
    driver = make_driver()
    trip = book(scheduler, make_vehicle(odometer=1000), driver)
    scheduler.start_trip(trip)
    assert driver.total_wage == 0
    scheduler.complete_trip(trip, FINISH, 1250)
    assert trip.distance_km == 250
    assert driver.total_wage == 250 * constants.DRIVER_WAGE_PER_KM
    second = book(scheduler, trip.vehicle, driver)
    scheduler.start_trip(second)
    scheduler.complete_trip(second, NOW, 1300)            # wages accumulate
    assert driver.total_wage == 300 * constants.DRIVER_WAGE_PER_KM


# ==========================================================================================
# Route
# ==========================================================================================
@pytest.mark.parametrize("bad", [
    {"name": ""}, {"name": "   "}, {"name": None},
    {"inspection_point": ""}, {"inspection_point": " "},
    {"stop_overs": -1}, {"stop_overs": 1.5}, {"stop_overs": True},
    {"distance_km": 0}, {"distance_km": -10}, {"distance_km": 10.5}, {"distance_km": "far"},
])
def test_route_rejects_bad_data(bad):
    with pytest.raises(ValidationError):
        make_route(**bad)


def test_route_valid_edges_read_only_and_failed_route_keeps_ids_tidy():
    with pytest.raises(ValidationError):
        make_route(distance_km=0)
    route = make_route(name="  Kampala - Gulu  ", stop_overs=0)   # 0 stop-overs is allowed
    assert route.id == 1 and route.name == "Kampala - Gulu" and route.stop_overs == 0
    for field in ("name", "distance_km", "stop_overs", "inspection_point"):
        with pytest.raises(AttributeError):
            setattr(route, field, "x")


def test_route_dict_round_trip_revalidates():
    route = make_route()
    clone = Route.from_dict(route.to_dict())
    assert clone == route and clone.to_dict() == route.to_dict()
    with pytest.raises(ValidationError):
        Route.from_dict({**route.to_dict(), "distance_km": 0})
    with pytest.raises(ValidationError):
        Route.from_dict({"name": "x"})


# ==========================================================================================
# Trip: construction, start, edits
# ==========================================================================================
def test_trip_rejects_bad_data_and_wrong_object_types():
    good = {"start_location": "Kampala, Central", "finish_location": "Gulu, Northern",
            "cargo_weight_kg": 100, "start_time": START}
    refs = {"customer": make_customer(), "route": make_route(), "vehicle": make_vehicle(),
            "driver": make_driver()}
    bad_values = [
        {"start_location": "Kampala"}, {"finish_location": ""}, {"start_time": "now"},
        {"start_time": datetime(2026, 1, 1, tzinfo=NOW.astimezone().tzinfo)}, {"trip_id": 0},
        {"customer": object()}, {"route": "Kampala - Gulu"}, {"vehicle": None},
        {"driver": make_customer()},                      # a Customer is not a Driver
    ]
    for bad in bad_values:
        with pytest.raises(ValidationError):
            Trip(**{**refs, **good, **bad})


def test_failed_trip_does_not_consume_an_id():
    with pytest.raises(ValidationError):
        build_trip(cargo_weight_kg=10**9)
    assert build_trip().id == 1


def test_start_records_odometer_and_puts_vehicle_in_use():
    trip = build_trip(vehicle=make_vehicle(odometer=4321))
    assert trip.odometer_start is None and trip.distance_km is None
    trip.start()
    assert trip.status is TripStatus.EN_ROUTE
    assert trip.odometer_start == 4321
    assert trip.vehicle.status is VehicleStatus.IN_USE
    assert trip.distance_km is None                      # only known once completed


def test_start_refused_by_vehicle_leaves_trip_pending():
    trip = build_trip(vehicle=make_vehicle(insured=False))   # not roadworthy
    with pytest.raises(IllegalStateError):
        trip.start()
    assert trip.status is TripStatus.PENDING
    assert trip.odometer_start is None
    assert trip.vehicle.status is VehicleStatus.AVAILABLE


def test_complete_refused_by_vehicle_leaves_trip_en_route():
    trip = build_trip()
    trip.start()
    trip.vehicle.send_to_maintenance()                   # fleet moved it away mid-trip
    with pytest.raises(IllegalStateError):
        trip.complete(FINISH, 1200)
    assert trip.status is TripStatus.EN_ROUTE
    assert trip.odometer_finish is None and trip.finish_time is None


def test_editable_details_validate_and_publish_updates():
    trip = build_trip()
    seen = capture_events()
    trip.start_location = "Jinja, Eastern"
    trip.finish_location = "Arua, West Nile"
    assert (trip.start_location, trip.finish_location) == ("Jinja, Eastern", "Arua, West Nile")
    with pytest.raises(ValidationError):
        trip.start_location = "Jinja"
    with pytest.raises(ValidationError):
        trip.finish_location = "  "
    assert trip.start_location == "Jinja, Eastern"       # a rejected edit changes nothing
    assert [(e.action, e.table, e.record_id) for e in seen] == [
        (AuditAction.UPDATE, "trip", trip.id)] * 2


def test_en_route_trip_may_still_be_edited():
    """Allowed (finance fines it - PaymentService.fine_for_modification); only COMPLETED locks."""
    trip = build_trip()
    trip.start()
    trip.finish_location = "Arua, West Nile"
    assert trip.finish_location == "Arua, West Nile"


def test_describe_is_polymorphic_over_mixed_list():
    trip = build_trip()
    mixed = [make_route(), trip, trip.vehicle, trip.customer, trip.driver]
    assert all(isinstance(item, Describable) for item in mixed)
    lines = [item.describe() for item in mixed]            # one call, five different classes
    assert all(isinstance(line, str) and line for line in lines)
    assert "Kampala - Gulu" in lines[0] and "340 km" in lines[0]
    assert "pending" in lines[1] and "AB123CD" in lines[1] and "Kampala, Central" in lines[1]
    assert len(set(lines)) == len(lines)


# ==========================================================================================
# TripScheduler
# ==========================================================================================
def test_schedule_rejects_vehicle_not_available_or_not_roadworthy():
    scheduler = TripScheduler()
    in_use = make_vehicle()
    in_use.assign()
    in_maintenance = make_vehicle(plate="CD456EF")
    in_maintenance.send_to_maintenance()
    uninsured = make_vehicle(plate="EF789GH", insured=False)
    overdue = make_vehicle(plate="GH012IJ")
    overdue.set_next_maintenance_due(clock.today() - timedelta(days=1))
    for vehicle in (in_use, in_maintenance, uninsured, overdue):
        with pytest.raises(IllegalStateError):
            book(scheduler, vehicle)
    assert scheduler.trips == ()


def test_schedule_validates_inputs_and_keeps_ids_tidy():
    scheduler = TripScheduler()
    with pytest.raises(ValidationError):
        book(scheduler, cargo_weight_kg=99_999)
    with pytest.raises(ValidationError):
        book(scheduler, start_location="Kampala")
    with pytest.raises(ValidationError):
        scheduler.schedule(customer=make_customer(), route=make_route(), vehicle="truck",
                           driver=make_driver(), start_location="Kampala, Central",
                           finish_location="Gulu, Northern", cargo_weight_kg=1, start_time=START)
    assert scheduler.trips == ()
    assert book(scheduler).id == 1


def test_schedule_publishes_insert_and_transitions_publish_updates():
    scheduler = TripScheduler()
    seen = capture_events()
    trip = book(scheduler)
    assert [(e.action, e.table, e.record_id) for e in seen] == [
        (AuditAction.INSERT, "trip", trip.id)]
    seen.clear()
    scheduler.start_trip(trip)
    trip_events = [e for e in seen if e.table == "trip"]
    assert [(e.action, e.record_id) for e in trip_events] == [(AuditAction.UPDATE, trip.id)]
    assert [e.table for e in seen].count("vehicle") == 1          # Vehicle.assign() audits itself
    seen.clear()
    scheduler.complete_trip(trip, FINISH, 1200)
    trip_events = [e for e in seen if e.table == "trip"]
    assert [(e.action, e.record_id) for e in trip_events] == [(AuditAction.UPDATE, trip.id)]
    assert all(e.timestamp == NOW for e in seen)                  # time comes from bfl.core.clock


def test_refused_operations_publish_nothing():
    scheduler = TripScheduler()
    trip = book(scheduler)
    scheduler.start_trip(trip)
    seen = capture_events()
    with pytest.raises(IllegalStateError):
        book(scheduler, trip.vehicle)
    with pytest.raises(IllegalStateError):
        scheduler.start_trip(trip)
    with pytest.raises(ValidationError):
        scheduler.complete_trip(trip, FINISH, 900)
    assert seen == []


def test_scheduler_only_handles_trips_it_tracks():
    scheduler = TripScheduler()
    stranger = build_trip()
    with pytest.raises(ValidationError):
        scheduler.start_trip(stranger)
    with pytest.raises(ValidationError):
        scheduler.complete_trip(stranger, FINISH, 1200)
    with pytest.raises(ValidationError):
        scheduler.start_trip("trip 1")
    with pytest.raises(ValidationError):
        TripScheduler(["not a trip"])
    adopted = TripScheduler([stranger])                   # e.g. trips loaded from JSON
    adopted.start_trip(stranger)
    assert stranger.status is TripStatus.EN_ROUTE


def test_start_trip_rechecks_driver_and_double_booking():
    scheduler = TripScheduler()
    driver = make_driver()
    first = book(scheduler, make_vehicle(), driver)
    second = book(scheduler, make_vehicle(plate="CD456EF"), driver)   # both pending: allowed
    scheduler.start_trip(first)
    with pytest.raises(IllegalStateError):                # driver is now on `first`
        scheduler.start_trip(second)
    assert second.status is TripStatus.PENDING
    scheduler.complete_trip(first, FINISH, 1200)
    for _ in range(constants.MAX_VIOLATIONS + 1):         # driver loses eligibility meanwhile
        driver.add_violation()
    with pytest.raises(IllegalStateError):
        scheduler.start_trip(second)
    assert second.status is TripStatus.PENDING


def test_complete_trip_requires_whole_number_odometer_before_changing_anything():
    scheduler = TripScheduler()
    driver = make_driver()
    trip = book(scheduler, driver=driver)
    scheduler.start_trip(trip)
    with pytest.raises(ValidationError):
        scheduler.complete_trip(trip, FINISH, 1200.5)
    assert trip.status is TripStatus.EN_ROUTE and driver.total_wage == 0


def test_scheduler_queries():
    scheduler = TripScheduler()
    truck = make_vehicle()
    tricycle = make_vehicle(TriCycle, plate="CD456EF", max_weight=500)
    small_truck = make_vehicle(ShortDistanceTruck, plate="EF789GH", max_weight=3000)
    busy = make_vehicle(plate="GH012IJ")
    busy.assign()
    broken = make_vehicle(plate="IJ345KL", insured=False)
    vehicles = [truck, tricycle, small_truck, busy, broken]
    assert scheduler.available_vehicles(vehicles, 400) == [truck, tricycle, small_truck]
    assert scheduler.available_vehicles(vehicles, 2000) == [truck, small_truck]
    assert scheduler.available_vehicles(vehicles, 4000) == [truck]
    for bad in (0, -1, 1.5):
        with pytest.raises(ValidationError):
            scheduler.available_vehicles(vehicles, bad)

    lorry = make_driver()
    bike = make_driver(licence=LicenceCode.A, distance=DriverDistance.SHORT,
                       email="b@example.com", phone="256700555666")
    banned = make_driver(violations=constants.MAX_VIOLATIONS + 1,
                         email="c@example.com", phone="256700777888")
    assert scheduler.eligible_drivers([lorry, bike, banned], truck) == [lorry]
    assert scheduler.eligible_drivers([lorry, bike, banned], tricycle) == [bike]

    mine, other = make_customer(), make_customer(email="other@example.com", phone="256700999000")
    t1 = book(scheduler, truck, lorry, customer=mine)
    t2 = book(scheduler, make_vehicle(plate="KL678MN"), lorry, customer=other)
    t3 = book(scheduler, tricycle, bike, customer=mine, cargo_weight_kg=100)
    assert scheduler.trips_for_driver(lorry) == [t1, t2]
    assert scheduler.trips_for_driver(bike) == [t3]
    assert scheduler.trips_for_customer(mine) == [t1, t3]
    assert scheduler.trips_for_customer(other) == [t2]
    assert scheduler.trips_for_driver(banned) == []
    assert isinstance(scheduler.trips, tuple)


def test_scheduler_does_not_expose_its_internal_list():
    start = [build_trip()]
    scheduler = TripScheduler(start)
    start.clear()                                         # caller's list is copied, not shared
    assert len(scheduler.trips) == 1
    with pytest.raises(AttributeError):
        scheduler.trips.append(1)


def test_same_scheduler_code_path_for_every_vehicle_type():
    """Polymorphism: the scheduler never asks 'which kind of vehicle?' - it just calls the
    Vehicle / Driver interface, so a new vehicle subclass needs no change in trips."""
    scheduler = TripScheduler()
    cases = [
        (make_vehicle(LongDistanceTruck, plate="AB123CD", max_weight=5000),
         make_driver(LicenceCode.C, DriverDistance.LONG)),
        (make_vehicle(ShortDistanceTruck, plate="CD456EF", max_weight=3000),
         make_driver(LicenceCode.C1, DriverDistance.MEDIUM, email="b@example.com",
                     phone="256700555666")),
        (make_vehicle(TriCycle, plate="EF789GH", max_weight=500),
         make_driver(LicenceCode.A, DriverDistance.SHORT, email="c@example.com",
                     phone="256700777888")),
    ]
    for vehicle, driver in cases:
        trip = book(scheduler, vehicle, driver, cargo_weight_kg=100)
        scheduler.start_trip(trip)
        scheduler.complete_trip(trip, FINISH, 1100)
        assert trip.status is TripStatus.COMPLETED
        assert vehicle.status is VehicleStatus.AVAILABLE and vehicle.odometer == 1100
        assert driver.total_wage == 100 * constants.DRIVER_WAGE_PER_KM
    assert len(scheduler.trips) == 3


# ==========================================================================================
# Persistence + compatibility with the other modules
# ==========================================================================================
def _refs(trip):
    return {"customers": [trip.customer], "routes": [trip.route], "vehicles": [trip.vehicle],
            "drivers": [trip.driver]}


def test_trip_dict_round_trip_in_every_status():
    scheduler = TripScheduler()
    pending = book(scheduler)
    running = book(scheduler, make_vehicle(plate="CD456EF"),
                   make_driver(email="b@example.com", phone="256700555666"))
    done = book(scheduler, make_vehicle(plate="EF789GH"),
                make_driver(email="c@example.com", phone="256700777888"))
    scheduler.start_trip(running)
    scheduler.start_trip(done)
    scheduler.complete_trip(done, FINISH, 1400)
    for trip in (pending, running, done):
        data = trip.to_dict()
        assert set(data) >= {"id", "customer_id", "route_id", "vehicle_id", "driver_id", "status"}
        assert all(not hasattr(v, "id") for v in data.values())      # ids only, no objects
        seen = capture_events()
        clone = Trip.from_dict(data, **_refs(trip))
        assert clone == trip and clone.to_dict() == data
        assert clone.status is trip.status and clone.distance_km == trip.distance_km
        assert clone.vehicle is trip.vehicle and clone.driver is trip.driver
        assert seen == []                                           # loading is not auditable
    running_clone = Trip.from_dict(running.to_dict(), **_refs(running))
    assert running_clone.vehicle.status is VehicleStatus.IN_USE     # restored, not re-assigned
    mapped = Trip.from_dict(done.to_dict(), customers={done.customer.id: done.customer},
                            routes={done.route.id: done.route},
                            vehicles={done.vehicle.id: done.vehicle},
                            drivers={done.driver.id: done.driver})
    assert mapped == done


def test_trip_from_dict_rejects_corrupt_data():
    trip = build_trip()
    trip.start()
    trip.complete(FINISH, 1200)
    good, refs = trip.to_dict(), _refs(trip)
    corrupt = [
        {"status": "teleporting"}, {"status": "pending"}, {"status": "en route"},
        {"odometer_finish": 900}, {"finish_time": None}, {"finish_time": "not a date"},
        {"finish_time": (NOW + timedelta(days=1)).isoformat()},
        {"finish_time": (START - timedelta(hours=1)).isoformat()},
        {"cargo_weight_kg": 10**9}, {"start_location": "Kampala"}, {"driver_id": 999},
    ]
    for change in corrupt:
        with pytest.raises(ValidationError):
            Trip.from_dict({**good, **change}, **refs)
    with pytest.raises(ValidationError):
        Trip.from_dict({k: v for k, v in good.items() if k != "route_id"}, **refs)
    with pytest.raises(ValidationError):
        Trip.from_dict(good)                                          # no objects to resolve to


def test_trip_contract_used_by_logs_finance_and_system():
    """The attribute names other modules read (see each stub's docstring) exist and behave."""
    trip = build_trip()
    assert trip.status is TripStatus.PENDING                          # fuel log / payments
    assert trip.vehicle.vehicle_type is trip.vehicle.vehicle_type     # pricing
    assert trip.route.distance_km == 340 and trip.cargo_weight_kg == 2000
    assert trip.driver.is_eligible(trip.vehicle.vehicle_type)         # access control (own trips)
    assert trip.vehicle.fuel_capacity == 100
    assert trip == Trip.from_dict(trip.to_dict(), **_refs(trip))      # Entity equality by id
    assert len({trip, Trip.from_dict(trip.to_dict(), **_refs(trip))}) == 1
    assert trip in [trip] and repr(trip) == "<Trip #1>"
    assert Trip._scope() == "trip" and Route._scope() == "route"
    other = build_trip()
    assert other.id == trip.id + 1 and other != trip


def test_ids_are_stable_and_explicit_ids_are_respected():
    trip = build_trip(trip_id=7)
    assert trip.id == 7 and build_trip().id == 8
    assert make_route(route_id=3).id == 3 and make_route().id == 4