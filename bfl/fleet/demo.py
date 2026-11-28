from datetime import date, timedelta

from bfl.fleet import (
    LongDistanceTruck,
    ShortDistanceTruck,
    TriCycle,
    Insurance,
)

from bfl.core.enums import VehicleStatus


# CREATE VEHICLES
truck1 = LongDistanceTruck(
    number_plate="ABC123D",
    brand="Volvo",
    model="FH",
    vin="ABCDEF1234567",
    year=2022,
    color="White",
    max_weight=5000,
    fuel_capacity=100,
    odometer=1000,
)

truck2 = ShortDistanceTruck(
    number_plate="DEF456G",
    brand="Isuzu",
    model="NQR",
    vin="GHIJKL1234567",
    year=2023,
    color="Blue",
    max_weight=3000,
    fuel_capacity=80,
)

bike = TriCycle(
    number_plate="GHI789J",
    brand="TVS",
    model="King",
    vin="MNOPQR1234567",
    year=2024,
    color="Red",
    max_weight=500,
    fuel_capacity=20,
)


# CREATE INSURANCE
insurance1 = Insurance(
    vehicle=truck1,
    insurer="Jubilee",
    policy_number="ABCDE1234",
    start_date=date.today() - timedelta(days=1),
    end_date=date.today() + timedelta(days=365),
    premium_amount=500000,
)

insurance2 = Insurance(
    vehicle=truck2,
    insurer="UAP",
    policy_number="FGHIJ1234",
    start_date=date.today() - timedelta(days=1),
    end_date=date.today() + timedelta(days=365),
    premium_amount=300000,
)

insurance3 = Insurance(
    vehicle=bike,
    insurer="Jubilee",
    policy_number="KLMNO1234",
    start_date=date.today() - timedelta(days=1),
    end_date=date.today() + timedelta(days=365),
    premium_amount=100000,
)


# POLYMORPHISM
vehicles = [truck1, truck2, bike]

for vehicle in vehicles:

    print("\n---------------------")
    print(vehicle.describe())
    print("Type:", vehicle.vehicle_type)
    print("Service interval:", vehicle.service_interval_km())
    print("Range:", vehicle.estimated_range_km())
    print("Roadworthy:", vehicle.is_roadworthy())


# VEHICLE ASSIGNMENT
truck1.assign()

print("\nTruck status:", truck1.status)

truck1.release(1500)

print("Updated odometer:", truck1.odometer)
print("Updated status:", truck1.status)


# MAINTENANCE
truck2.send_to_maintenance()

print("\nTruck 2 status:", truck2.status)