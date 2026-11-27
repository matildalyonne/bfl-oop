"""OWNER #6 - SYSTEM LAYER.  File: Company (the AGGREGATE that holds everything).

RELATIONSHIP to explain in UML: Company aggregates (hollow diamond) staff, vehicles, customers, routes,
trips, payments, logs - they can exist in the abstract without it, it just manages them.

  * add_staff / add_vehicle / add_customer / add_route / add_trip / add_payment / add_log
  * get_staff(id) / get_vehicle(id) / ... raise ValidationError if not found
  * enforce UNIQUENESS the DB did with UNIQUE: staff email/phone, vehicle plate/VIN,
    customer email/phone, insurance policy number, licence number
  * collections exposed as TUPLES (callers must not mutate your internal lists)
  * staff_by_role(role) -> list
  * publish INSERT events via bfl.core.events when something is added
"""
from __future__ import annotations


class Company:
    def __init__(self, name: str = "BFL") -> None:
        raise NotImplementedError("TODO #6")

    def add_staff(self, staff): raise NotImplementedError("TODO #6")
    def add_vehicle(self, vehicle): raise NotImplementedError("TODO #6")
    def add_customer(self, customer): raise NotImplementedError("TODO #6")
    def add_route(self, route): raise NotImplementedError("TODO #6")
    def add_trip(self, trip): raise NotImplementedError("TODO #6")
    def add_payment(self, payment): raise NotImplementedError("TODO #6")
    def add_log(self, log): raise NotImplementedError("TODO #6")

    def get_staff(self, staff_id: int): raise NotImplementedError("TODO #6")
    def get_vehicle(self, vehicle_id: int): raise NotImplementedError("TODO #6")
    def get_customer(self, customer_id: int): raise NotImplementedError("TODO #6")
    def get_trip(self, trip_id: int): raise NotImplementedError("TODO #6")

    def staff_by_role(self, role) -> list: raise NotImplementedError("TODO #6")

    @property
    def staff(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def vehicles(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def customers(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def routes(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def trips(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def payments(self) -> tuple: raise NotImplementedError("TODO #6")
    @property
    def logs(self) -> tuple: raise NotImplementedError("TODO #6")
