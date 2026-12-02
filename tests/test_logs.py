"""OWNER #4. Tests for logs and maintenance scheduling."""
from datetime import date, datetime, timedelta

import pytest

from bfl.core import clock
from bfl.core.enums import TripStatus
from bfl.core.exceptions import IllegalStateError, ValidationError
from bfl.customers import Customer
from bfl.fleet import Insurance, LongDistanceTruck
from bfl.logs import FuelLog, MaintenanceLog, MaintenanceScheduler
from bfl.people import Driver, Mechanic
from bfl.trips import Route, Trip


NOW = datetime(2026, 12, 2, 12, 0)


@pytest.fixture(autouse=True)
def fixed_clock():
    clock.set_fixed_now(NOW)
    yield
    clock.reset()


def staff_kwargs():
    return {
        "first_name": "Caleb",
        "last_name": "Kironde",
        "email": "caleb@example.com",
        "phone": "256700123456",
        "address": "Mukono",
        "date_of_appointment": date(2020, 1, 1),
        "dob": date(1990, 1, 1),
    }


def make_vehicle():
    vehicle = LongDistanceTruck(
        number_plate="AB123CD",
        brand="Volvo",
        model="FH",
        vin="ABCDEF1234567",
        year=2022,
        color="White",
        max_weight=5000,
        fuel_capacity=100,
        odometer=1000,
    )
    Insurance(
        vehicle=vehicle,
        insurer="Jubilee",
        policy_number="ABCDE1234",
        start_date=clock.today() - timedelta(days=1),
        end_date=clock.today() + timedelta(days=365),
        premium_amount=500000,
    )
    return vehicle


def make_mechanic():
    return Mechanic(**staff_kwargs(), branch="Mukono", salary=300000)


def make_driver():
    from bfl.core.enums import DriverDistance, LicenceCode, MedicalGrade

    return Driver(
        **staff_kwargs(),
        licence_number="12345678",
        licence_code=LicenceCode.C,
        distance=DriverDistance.LONG,
        medical=MedicalGrade.A,
    )


def make_en_route_trip():
    vehicle = make_vehicle()
    driver = make_driver()
    customer = Customer(
        name="Nile Grain Ltd",
        location="Kampala, Central",
        phone="256700111222",
        email="orders@nilegrain.example",
        nature_of_company="Wholesale grain",
    )
    route = Route(
        name="Kampala - Gulu",
        distance_km=340,
        stop_overs=2,
        inspection_point="Karuma",
    )
    trip = Trip(
        customer=customer,
        route=route,
        vehicle=vehicle,
        driver=driver,
        start_location="Kampala, Central",
        finish_location="Gulu, Northern",
        cargo_weight_kg=2000,
        start_time=NOW - timedelta(hours=10),
    )
    trip.start()
    return trip


def test_fuel_log_only_for_en_route_trip():
    trip = make_en_route_trip()
    trip.complete(NOW - timedelta(hours=1), 1200)
    with pytest.raises(ValidationError):
        FuelLog(
            logged_by=make_mechanic(),
            trip=trip,
            driver=trip.driver,
            litres=10,
            cost_per_litre=5000,
        )


def test_fuel_log_driver_must_match_trip():
    trip = make_en_route_trip()
    with pytest.raises(ValidationError):
        FuelLog(
            logged_by=make_mechanic(),
            trip=trip,
            driver=make_driver(),
            litres=10,
            cost_per_litre=5000,
        )


def test_fuel_litres_cannot_exceed_capacity():
    trip = make_en_route_trip()
    with pytest.raises(ValidationError):
        FuelLog(
            logged_by=make_mechanic(),
            trip=trip,
            driver=trip.driver,
            litres=101,
            cost_per_litre=5000,
        )


def test_total_cost_is_derived():
    trip = make_en_route_trip()
    log = FuelLog(
        logged_by=make_mechanic(),
        trip=trip,
        driver=trip.driver,
        litres=20,
        cost_per_litre=5000,
    )
    assert log.total_cost == 100000
    assert log.cost() == 100000


def test_maintenance_log_updates_vehicle_next_due():
    vehicle = make_vehicle()
    due = clock.today() + timedelta(days=60)
    log = MaintenanceLog(
        logged_by=make_mechanic(),
        vehicle=vehicle,
        mechanic=make_mechanic(),
        odometer=1200,
        service_type="Engine oil",
        cost_amount=250000,
        next_due_date=due,
    )
    assert vehicle.next_maintenance_due == due
    assert log.cost() == 250000


def test_overdue_and_due_soon():
    vehicle = make_vehicle()
    other = make_vehicle()
    other._number_plate = "CD456EF"
    vehicle.set_next_maintenance_due(clock.today() - timedelta(days=1))
    other.set_next_maintenance_due(clock.today() + timedelta(days=10))
    scheduler = MaintenanceScheduler()

    assert scheduler.overdue([vehicle, other]) == [vehicle]
    assert scheduler.due_soon([vehicle, other]) == [other]


def test_polymorphic_cost_and_describe_over_mixed_logs():
    trip = make_en_route_trip()
    fuel = FuelLog(
        logged_by=make_mechanic(),
        trip=trip,
        driver=trip.driver,
        litres=10,
        cost_per_litre=5000,
    )
    maintenance = MaintenanceLog(
        logged_by=make_mechanic(),
        vehicle=trip.vehicle,
        mechanic=make_mechanic(),
        odometer=1100,
        service_type="Tyres",
        cost_amount=300000,
        next_due_date=clock.today() + timedelta(days=30),
    )

    mixed_logs = [fuel, maintenance]
    assert [log.cost() for log in mixed_logs] == [50000, 300000]
    assert all(log.describe() for log in mixed_logs)
