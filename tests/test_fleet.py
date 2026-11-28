from datetime import date, timedelta
import pytest
from bfl.fleet import LongDistanceTruck, ShortDistanceTruck, TriCycle, Insurance
from bfl.core.enums import VehicleStatus
from bfl.core.exceptions import ValidationError, IllegalStateError
from bfl.core import clock

@pytest.fixture
def truck():
    return LongDistanceTruck(number_plate='ab123cd', brand='Volvo', model='FH', vin='ABCDEF1234567', year=2022, color='White', max_weight=5000, fuel_capacity=100, odometer=1000)

def policy_for(vehicle, start=None, end=None):
    start = start or date.today() - timedelta(days=1)
    end = end or date.today() + timedelta(days=365)
    return Insurance(vehicle=vehicle, insurer='Test Insurance', policy_number='ABCDE1234', start_date=start, end_date=end, premium_amount=100000)

def test_plate_and_vin_normalised_and_validated(truck):
    assert truck.number_plate == 'AB123CD'
    assert truck.vin == 'ABCDEF1234567'
    with pytest.raises(ValidationError):
        LongDistanceTruck(number_plate='bad', brand='Volvo', model='FH', vin='bad', year=2022, color='White', max_weight=1, fuel_capacity=1)

def test_weight_and_capacity_must_be_positive():
    args = dict(number_plate='AB123CD', brand='Volvo', model='FH', vin='ABCDEF1234567', year=2022, color='White')
    with pytest.raises(ValidationError): LongDistanceTruck(**args, max_weight=0, fuel_capacity=1)
    with pytest.raises(ValidationError): LongDistanceTruck(**args, max_weight=1, fuel_capacity=0)

def test_odometer_only_increases(truck):
    truck.assign if False else None
    policy_for(truck)
    truck.assign(); truck.release(1200)
    assert truck.odometer == 1200
    with pytest.raises(IllegalStateError): truck.assign(); truck.release(1100)

def test_assign_requires_valid_insurance(truck):
    with pytest.raises(IllegalStateError): truck.assign()
    policy_for(truck)
    truck.assign()
    assert truck.status is VehicleStatus.IN_USE

def test_assign_blocked_by_overdue_maintenance(truck):
    policy_for(truck)
    truck.set_next_maintenance_due(date.today() - timedelta(days=1))
    with pytest.raises(IllegalStateError): truck.assign()

def test_illegal_status_transitions_rejected(truck):
    with pytest.raises(IllegalStateError): truck.release(1200)
    with pytest.raises(IllegalStateError): truck.return_from_maintenance()
    truck.send_to_maintenance()
    with pytest.raises(IllegalStateError): truck.assign()
    policy_for(truck)
    truck.return_from_maintenance()
    assert truck.status is VehicleStatus.AVAILABLE

def test_insurance_dates_and_policy_number(truck):
    with pytest.raises(ValidationError): policy_for(truck, date.today(), date.today())
    with pytest.raises(ValidationError): Insurance(vehicle=truck, insurer='Insurer', policy_number='BAD', start_date=date.today(), end_date=date.today()+timedelta(days=5), premium_amount=1)
    p = policy_for(truck)
    assert p.is_valid_on(date.today())
    assert not p.is_valid_on(date.today()+timedelta(days=500))

def test_polymorphic_service_interval_and_range():
    base = dict(number_plate='AB123CD', brand='Brand', model='Model', vin='ABCDEF1234567', year=2022, color='White', max_weight=1000, fuel_capacity=10)
    vehicles = [LongDistanceTruck(**base), ShortDistanceTruck(**base), TriCycle(**base)]
    assert [v.service_interval_km() for v in vehicles] == [10000, 7500, 5000]
    assert all(v.estimated_range_km() > 0 for v in vehicles)
    assert all(v.describe() for v in vehicles)
