"""Company aggregate: owns collections, enforces cross-entity uniqueness and emits insert events."""
from bfl.core.events import events
from bfl.core.enums import AuditAction, Role
from bfl.core.exceptions import ValidationError
from bfl.people import Staff, Driver
from bfl.fleet import Vehicle
from bfl.fleet.insurance import Insurance
from bfl.customers import Customer
from bfl.trips import Route, Trip
from bfl.finance.payment import Payment
from bfl.logs import Log

class Company:
    def __init__(self, name="BFL"):
        if not isinstance(name, str) or not name.strip(): raise ValidationError("Company name cannot be empty.")
        self.name = name.strip()
        self._staff=[]; self._vehicles=[]; self._customers=[]; self._routes=[]
        self._trips=[]; self._payments=[]; self._logs=[]
    def _add(self, pool, obj, cls, table, unique=()):
        if not isinstance(obj, cls): raise ValidationError(f"{table} must be a {cls.__name__} object.")
        if obj in pool: raise ValidationError(f"{table} is already registered.")
        for attr, value in unique:
            if value is not None and any(getattr(item, attr, None) == value for item in pool):
                raise ValidationError(f"Duplicate {table} {attr}: {value!r}.")
        pool.append(obj)
        events.publish(AuditAction.INSERT, table, obj.id)
        return obj
    def add_staff(self, x):
        return self._add(self._staff,x,Staff,"staff",(("email",x.email),("phone",x.phone),("licence_number",getattr(x,"licence_number",None))))
    def add_vehicle(self, x):
        return self._add(self._vehicles,x,Vehicle,"vehicle",(("number_plate",x.number_plate),("vin",x.vin)))
    def add_customer(self, x):
        return self._add(self._customers,x,Customer,"customer",(("email",x.email),("phone",x.phone)))
    def add_insurance(self, policy):
        from bfl.fleet import Insurance
        if not isinstance(policy, Insurance): raise ValidationError("policy must be an Insurance object.")
        if policy.vehicle not in self._vehicles: raise ValidationError("Insurance vehicle must be registered first.")
        if any(p.policy_number == policy.policy_number for v in self._vehicles for p in v.insurances if p is not policy):
            raise ValidationError(f"Duplicate insurance policy number: {policy.policy_number}.")
        return policy
    def add_route(self,x): return self._add(self._routes,x,Route,"route")
    def add_trip(self,x): return self._add(self._trips,x,Trip,"trip")
    def add_payment(self,x): return self._add(self._payments,x,Payment,"payment")
    def add_log(self,x): return self._add(self._logs,x,Log,"log")
    def _get(self,pool, ident, label):
        for x in pool:
            if x.id == ident: return x
        raise ValidationError(f"{label} #{ident} was not found.")
    def get_staff(self,i): return self._get(self._staff,i,"Staff")
    def get_vehicle(self,i): return self._get(self._vehicles,i,"Vehicle")
    def get_customer(self,i): return self._get(self._customers,i,"Customer")
    def get_trip(self,i): return self._get(self._trips,i,"Trip")
    def staff_by_role(self, role):
        role=Role.parse(role); return [s for s in self._staff if s.role is role]
    @property
    def staff(self): return tuple(self._staff)
    @property
    def vehicles(self): return tuple(self._vehicles)
    @property
    def customers(self): return tuple(self._customers)
    @property
    def routes(self): return tuple(self._routes)
    @property
    def trips(self): return tuple(self._trips)
    @property
    def payments(self): return tuple(self._payments)
    @property
    def logs(self): return tuple(self._logs)
