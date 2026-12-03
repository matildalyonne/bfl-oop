"""JSON persistence for the Company aggregate.

The repository serializes entities in dependency order and reconstructs references by id.
"""
import json
from pathlib import Path
from bfl.core.exceptions import ValidationError
from bfl.customers import Customer
from bfl.trips import Route, Trip
from bfl.finance.payment import Payment
from .company import Company

class JsonRepository:
    def __init__(self, path="data/bfl.json"):
        self.path=Path(path)
    def save(self, company):
        payload={"name":company.name,
          "customers":[x.to_dict() for x in company.customers],
          "routes":[x.to_dict() for x in company.routes],
          "staff":[self._staff_data(x) for x in company.staff],
          "vehicles":[self._vehicle_data(x) for x in company.vehicles],
          "insurances":[self._insurance_data(policy) for vehicle in company.vehicles for policy in vehicle.insurances],
          "trips":[x.to_dict() for x in company.trips],
          "payments":[x.to_dict() for x in company.payments],
          "logs":[self._log_data(x) for x in company.logs]}
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text(json.dumps(payload,indent=2),encoding="utf-8")
    def load(self):
        if not self.path.exists(): raise ValidationError(f"Repository file not found: {self.path}")
        try: d=json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e: raise ValidationError(f"Invalid repository file: {e}") from None
        c=Company(d.get("name","BFL"))
        for x in d.get("customers",[]): c.add_customer(Customer.from_dict(x))
        for x in d.get("routes",[]): c.add_route(Route.from_dict(x))
        # Staff, vehicle and log records are deliberately checked for supported serializers.
        staff={}
        for x in d.get("staff",[]):
            obj=self._staff_from(x); c.add_staff(obj); staff[obj.id]=obj
        vehicles={}
        for x in d.get("vehicles",[]):
            obj=self._vehicle_from(x); c.add_vehicle(obj); vehicles[obj.id]=obj
        for x in d.get("insurances",[]):
            from datetime import date
            from bfl.fleet import Insurance
            vehicle=vehicles[x["vehicle_id"]]
            c.add_insurance(Insurance(vehicle=vehicle,insurer=x["insurer"],policy_number=x["policy_number"],
                start_date=date.fromisoformat(x["start_date"]),end_date=date.fromisoformat(x["end_date"]),
                premium_amount=x["premium_amount"],policy_id=x["id"]))
        for x in d.get("trips",[]):
            t=Trip.from_dict(x,customers={o.id:o for o in c.customers},
                routes={o.id:o for o in c.routes},vehicles=vehicles,
                drivers={o.id:o for o in c.staff if getattr(o,"role",None).value=="driver"})
            c.add_trip(t)
        trips={o.id:o for o in c.trips}
        for x in d.get("payments",[]): c.add_payment(Payment.from_dict(x,trip=trips[x["trip_id"]]))
        for x in d.get("logs",[]): c.add_log(self._log_from(x,staff,trips,vehicles))
        return c
    @staticmethod
    def _staff_data(x):
        from bfl.people import Driver, Mechanic, FinanceStaff, HRStaff
        base={k:getattr(x,k) for k in ("first_name","last_name","email","phone","address")}
        base.update({"id":x.id,"kind":type(x).__name__,"date_of_appointment":x.date_of_appointment.isoformat(),"dob":x.dob.isoformat()})
        if isinstance(x,Driver):
            base.update(licence_number=x.licence_number,licence_code=x.licence_code.value,
              distance=x.distance.value,medical=x.medical.value,traffic_violations=x.traffic_violations,total_wage=x.total_wage)
        else: base.update(branch=x.branch,salary=x.salary)
        if isinstance(x,Mechanic): base["jobs_completed"]=x.jobs_completed
        return base
    @staticmethod
    def _staff_from(d):
        from datetime import date
        from bfl.people import Driver, Mechanic, FinanceStaff, HRStaff
        common=dict(first_name=d["first_name"],last_name=d["last_name"],email=d["email"],phone=d["phone"],address=d["address"],
          date_of_appointment=date.fromisoformat(d["date_of_appointment"]),dob=date.fromisoformat(d["dob"]),staff_id=d["id"])
        kind=d["kind"]
        if kind=="Driver":
            from bfl.core.enums import LicenceCode,DriverDistance,MedicalGrade
            return Driver(**common,licence_number=d["licence_number"],licence_code=LicenceCode.parse(d["licence_code"]),
              distance=DriverDistance.parse(d["distance"]),medical=MedicalGrade.parse(d["medical"]),
              traffic_violations=d["traffic_violations"],total_wage=d["total_wage"])
        cls={"Mechanic":Mechanic,"FinanceStaff":FinanceStaff,"HRStaff":HRStaff}.get(kind)
        if cls is None: raise ValidationError(f"Unsupported staff type: {kind}")
        obj=cls(**common,branch=d["branch"],salary=d["salary"])
        if kind=="Mechanic": obj._jobs_completed=d.get("jobs_completed",0)
        return obj
    @staticmethod
    def _vehicle_data(x):
        from bfl.fleet import Insurance
        return {"id":x.id,"kind":type(x).__name__,"number_plate":x.number_plate,"brand":x.brand,"model":x.model,
          "vin":x.vin,"year":x.year,"color":x.color,"max_weight":x.max_weight,"fuel_capacity":x.fuel_capacity,
          "odometer":x.odometer,"status":x.status.value}
    @staticmethod
    def _vehicle_from(d):
        from bfl.fleet import LongDistanceTruck,ShortDistanceTruck,TriCycle
        from bfl.core.enums import VehicleStatus
        cls={"LongDistanceTruck":LongDistanceTruck,"ShortDistanceTruck":ShortDistanceTruck,"TriCycle":TriCycle}.get(d["kind"])
        if cls is None: raise ValidationError(f"Unsupported vehicle type: {d['kind']}")
        return cls(**{k:d[k] for k in ("number_plate","brand","model","vin","year","color","max_weight","fuel_capacity","odometer")},
                   status=VehicleStatus.parse(d["status"]),vehicle_id=d["id"])
    @staticmethod
    def _insurance_data(p):
        return {"id":p.id,"vehicle_id":p.vehicle.id,"insurer":p.insurer,
            "policy_number":p.policy_number,"start_date":p.start_date.isoformat(),
            "end_date":p.end_date.isoformat(),"premium_amount":p.premium_amount}
    @staticmethod
    def _log_data(x):
        from bfl.logs import FuelLog, MaintenanceLog
        base={"id":x.id,"kind":type(x).__name__,"logged_by_id":x.logged_by.id,
              "timestamp":x.timestamp.isoformat()}
        if isinstance(x,FuelLog):
            base.update(trip_id=x.trip.id,driver_id=x.driver.id,litres=x.litres,
                        cost_per_litre=x.cost_per_litre)
        elif isinstance(x,MaintenanceLog):
            base.update(vehicle_id=x.vehicle.id,mechanic_id=x.mechanic.id,driver_id=x.driver.id if x.driver else None,
                odometer=x.odometer,service_type=x.service_type,cost_amount=x.cost_amount,
                next_due_date=x.next_due_date.isoformat())
        else: raise ValidationError(f"Unsupported log type: {type(x).__name__}")
        return base
    @staticmethod
    def _log_from(d,staff,trips,vehicles):
        from datetime import date,datetime
        from bfl.logs import FuelLog,MaintenanceLog
        try:
            logged=staff[d["logged_by_id"]]
            timestamp=datetime.fromisoformat(d["timestamp"])
            if d["kind"]=="FuelLog":
                # Fuel logs are created while a trip is EN_ROUTE, but persistence is
                # loaded after the trip's final status. Revalidate against that historical state.
                from bfl.core.enums import TripStatus
                trip=trips[d["trip_id"]]
                saved_status=trip._status
                trip._status=TripStatus.EN_ROUTE
                try:
                    return FuelLog(logged_by=logged,trip=trip,driver=staff[d["driver_id"]],
                        litres=d["litres"],cost_per_litre=d["cost_per_litre"],
                        timestamp=timestamp,log_id=d["id"])
                finally:
                    trip._status=saved_status
            if d["kind"]=="MaintenanceLog":
                obj=MaintenanceLog(logged_by=logged,vehicle=vehicles[d["vehicle_id"]],
                    mechanic=staff[d["mechanic_id"]],driver=staff.get(d.get("driver_id")),
                    odometer=d["odometer"],service_type=d["service_type"],
                    cost_amount=d["cost_amount"],next_due_date=date.fromisoformat(d["next_due_date"]),
                    timestamp=timestamp,log_id=d["id"])
                return obj
            raise ValidationError(f"Unsupported log type: {d['kind']}")
        except KeyError as exc:
            raise ValidationError(f"Log data refers to an unknown or missing field: {exc}") from None
