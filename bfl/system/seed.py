"""Deterministic, validated demo records for the BFL walkthrough."""
from datetime import timedelta
from bfl.core import clock
from bfl.core.enums import DriverDistance, LicenceCode, MedicalGrade
from bfl.customers import Customer
from bfl.fleet import LongDistanceTruck, ShortDistanceTruck, TriCycle, Insurance
from bfl.people import Driver, Mechanic, FinanceStaff, HRStaff
from bfl.trips import Route

def load_demo_data(company):
    today=clock.today()
    company.add_customer(Customer(name="Pearl Grain Traders",location="Nakawa, Kampala",
        phone="256700000001",email="orders@pearlgrain.ug",nature_of_company="Grain wholesaler"))
    company.add_customer(Customer(name="Lakeside Supplies",location="Entebbe, Wakiso",
        phone="256700000002",email="dispatch@lakeside.ug",nature_of_company="General supplies"))
    company.add_route(Route(name="Kampala - Gulu",distance_km=330,stop_overs=2,inspection_point="Luweero, Central"))
    company.add_route(Route(name="Kampala - Entebbe",distance_km=40,stop_overs=1,inspection_point="Kajansi, Wakiso"))
    vehicles=[
      LongDistanceTruck(number_plate="BA123AA",brand="Volvo",model="FH",vin="ABCDEF1234567",year=2022,color="White",max_weight=5000,fuel_capacity=100,odometer=12000),
      ShortDistanceTruck(number_plate="BB234BB",brand="Isuzu",model="NQR",vin="GHIJKL1234567",year=2023,color="Blue",max_weight=3000,fuel_capacity=80,odometer=5000),
      TriCycle(number_plate="BC345CC",brand="TVS",model="King",vin="MNOPQR1234567",year=2024,color="Red",max_weight=500,fuel_capacity=20,odometer=1000)]
    for v in vehicles: company.add_vehicle(v)
    for v,insurer,policy,premium in zip(vehicles,("Jubilee","UAP","Jubilee"),
        ("ABCDE1234","FGHIJ1234","KLMNO1234"),(500000,300000,100000)):
        Insurance(vehicle=v,insurer=insurer,policy_number=policy,start_date=today-timedelta(days=30),
                  end_date=today+timedelta(days=365),premium_amount=premium)
    common=dict(date_of_appointment=today-timedelta(days=365),dob=today-timedelta(days=30*365),
                address="Kampala, Uganda")
    drivers=[
      Driver(**common,first_name="Daniel",last_name="Okello",email="daniel@bfl.ug",phone="256701000001",
        licence_number="12345678",licence_code=LicenceCode.C,distance=DriverDistance.LONG,medical=MedicalGrade.A),
      Driver(**common,first_name="Sarah",last_name="Nabirye",email="sarah@bfl.ug",phone="256701000002",
        licence_number="12345679",licence_code=LicenceCode.C1,distance=DriverDistance.MEDIUM,medical=MedicalGrade.B),
      Driver(**common,first_name="Peter",last_name="Mugisha",email="peter@bfl.ug",phone="256701000003",
        licence_number="12345680",licence_code=LicenceCode.A,distance=DriverDistance.SHORT,medical=MedicalGrade.A,
        traffic_violations=4)]
    for d in drivers: company.add_staff(d)
    company.add_staff(Mechanic(**common,first_name="Grace",last_name="Atim",email="grace@bfl.ug",
        phone="256701000004",branch="Kampala Workshop",salary=450000))
    company.add_staff(FinanceStaff(**common,first_name="Mark",last_name="Ssemanda",email="mark@bfl.ug",
        phone="256701000005",branch="Head Office",salary=600000))
    company.add_staff(HRStaff(**common,first_name="Ruth",last_name="Akello",email="ruth@bfl.ug",
        phone="256701000006",branch="Head Office",salary=550000))
