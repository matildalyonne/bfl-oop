# Owner #3 - Trips and dispatch
Classes: Route, Trip, TripScheduler  (files: `bfl/trips/route.py`, `trip.py`, `scheduler.py`; tests: `tests/test_trips.py`)

A **Route** describes a journey template, a **Trip** is one booking of a customer's cargo on a route
with a vehicle and a driver (a small state machine), and the **TripScheduler** enforces the rules that
need more than one object: double booking, driver eligibility, vehicle readiness and driver wages.

## 1. Classes, attributes, methods (Milestone 1)
Visibility: `_name` = private attribute, `name` = public read-only property, `name(...)` = public method.

**Route** (`Entity`, `Describable`) - id scope `"route"`

| Member | Visibility | Notes |
|---|---|---|
| `_name`, `_distance_km`, `_stop_overs`, `_inspection_point` | private | set once in the constructor |
| `name`, `distance_km`, `stop_overs`, `inspection_point` | public, read-only | no setters: a route never changes, so quotes stay stable |
| `describe()` | public | one-line text |
| `to_dict()` / `from_dict(data)` | public | JSON persistence; `from_dict` re-validates |

**Trip** (`Entity`, `Describable`) - id scope `"trip"`

| Member | Visibility | Notes |
|---|---|---|
| `_customer`, `_route`, `_vehicle`, `_driver` | private | references to objects (not ids) |
| `_start_location`, `_finish_location`, `_cargo_weight_kg`, `_start_time` | private | |
| `_status`, `_odometer_start`, `_odometer_finish`, `_finish_time` | private | the state-machine data |
| `customer`, `route`, `vehicle`, `driver`, `start_time` | public, read-only | |
| `status`, `odometer_start`, `odometer_finish`, `finish_time`, `distance_km` | public, read-only | `None` until they exist; `distance_km` is `None` until COMPLETED |
| `start_location`, `finish_location`, `cargo_weight_kg` | public, validating setters | refused once the trip is COMPLETED |
| `start()` | public | PENDING -> EN_ROUTE |
| `complete(finish_time, odometer_finish)` | public | EN_ROUTE -> COMPLETED |
| `describe()`, `to_dict()`, `from_dict(data, *, customers, routes, vehicles, drivers)` | public | |
| `_require_not_completed()`, `_changed()`, `_check_progress()` | private | guard, audit event, load-time consistency check |

**TripScheduler** - no base class (a service)

| Member | Visibility | Notes |
|---|---|---|
| `_trips` | private | the list of trips; `trips` returns a **tuple copy** |
| `schedule(...)` | public | validate, build a `Trip`, store it, publish INSERT |
| `start_trip(trip)`, `complete_trip(trip, finish_time, odometer_finish)` | public | |
| `has_conflict(vehicle, driver)` | public | is the vehicle **or** the driver on an EN_ROUTE trip? |
| `eligible_drivers(drivers, vehicle)`, `available_vehicles(vehicles, cargo_weight_kg)` | public | queries for the CLI |
| `trips_for_driver(driver)`, `trips_for_customer(customer)` | public | |
| `_check_vehicle_ready`, `_check_driver_eligible`, `_check_free`, `_en_route_clashes`, `_require_tracked` | private | the individual rules |

## 2. Relationships used and why (Milestone 1)
| Relationship | Multiplicity | Why |
|---|---|---|
| `Trip` -> `Customer` (association) | many trips : 1 customer | a customer exists without trips and outlives them |
| `Trip` -> `Route` (association) | many trips : 1 route | many trips share one route |
| `Trip` -> `Vehicle` (association) | many trips : 1 vehicle | one vehicle does many trips over time (one at a time) |
| `Trip` -> `Driver` (association) | many trips : 1 driver | same |
| `TripScheduler` o-- `Trip` (aggregation) | 1 : 0..* | the scheduler manages trips but does not own their lifetime; `Company` aggregates them too |
| `TripScheduler` ..> `Vehicle`, `Driver` (dependency) | | it calls `is_roadworthy()`, `is_eligible()`, `credit_wage()`, nothing more |
| `Trip` ..> `Vehicle` (dependency) | | `start()` calls `vehicle.assign()`, `complete()` calls `vehicle.release()` |
| `Route`, `Trip` --|> `Entity`, `Describable` (inheritance) | | shared id/equality and the `describe()` contract |

*Association, not composition:* deleting a trip must never delete a vehicle, driver, customer or route, so
`Trip` only holds references. (Composition is used in fleet, where a `Vehicle` owns its `Insurance`.)

**What other modules rely on** (names are fixed): `trip.status`, `.customer`, `.route`, `.vehicle`, `.driver`,
`.cargo_weight_kg`, `.distance_km`, `.start()`, `.complete(finish_time, odometer_finish)`, and `==` between
trips (by id, from `Entity`). Pricing reads `trip.route.distance_km` and `trip.vehicle.vehicle_type`; the fuel log
reads `trip.status`, `trip.driver`, `trip.vehicle.fuel_capacity`; access control reads `trip.driver` / `trip.customer`.
Import direction is respected: `trips` imports only `core`, `people`, `fleet` and `customers`.

## 3. Encapsulation and validation (Milestone 2)
Every attribute is private. State can only change through methods that check the rules first, and a failing
call changes nothing (the vehicle is changed *before* the trip, so a refusal from the vehicle cannot leave a
half-moved trip).

```python
# bfl/trips/trip.py
@property
def cargo_weight_kg(self) -> int:
    """Cargo weight in whole kg (> 0 and within the vehicle's maximum weight)."""
    return self._cargo_weight_kg

@cargo_weight_kg.setter
def cargo_weight_kg(self, value: int) -> None:
    self._require_not_completed()                      # a completed trip can never change
    self._cargo_weight_kg = _check_cargo(self._vehicle, value)   # > 0, whole, vehicle.can_carry
    self._changed()                                    # events.publish(UPDATE, "trip", id)

def complete(self, finish_time, odometer_finish) -> None:
    if self._status is not TripStatus.EN_ROUTE:
        raise IllegalStateError(...)
    ...                                                # time and odometer checks (below)
    self._vehicle.release(odometer_finish)             # vehicle first: may refuse
    self._finish_time = finish_time                    # trip changes only after it succeeded
    self._odometer_finish = odometer_finish
    self._status = TripStatus.COMPLETED
    self._changed()
```

Agreed rule: bad **data** -> `ValidationError`; bad **state / transition** -> `IllegalStateError`.

| Rule | Where | Error |
|---|---|---|
| route name and inspection point not empty; stop-overs >= 0; distance_km > 0 (whole numbers) | `Route.__init__` | ValidationError |
| customer / route / vehicle / driver are really a `Customer` / `Route` / `Vehicle` / `Driver` | `Trip.__init__` | ValidationError |
| start and finish location are `'Place, Area'` | `Trip` constructor and setters | ValidationError |
| cargo is a whole number > 0 and `vehicle.can_carry(cargo)` | `Trip` constructor and `cargo_weight_kg` setter | ValidationError |
| times are real, timezone-free `datetime`s | `Trip` | ValidationError |
| `start()` only from PENDING; vehicle must be available and roadworthy | `Trip.start` (vehicle does the check) | IllegalStateError |
| `complete()` only from EN_ROUTE | `Trip.complete` | IllegalStateError |
| finish time after start time and not in the future | `Trip.complete` | ValidationError |
| finish odometer is a whole number greater than the start odometer | `Trip.complete` | ValidationError |
| a COMPLETED trip rejects every change (`start`, `complete`, all setters) | `Trip._require_not_completed` | IllegalStateError |
| vehicle AVAILABLE and roadworthy to be scheduled | `TripScheduler.schedule` | IllegalStateError |
| driver passes `is_eligible(vehicle.vehicle_type)` (also re-checked at start) | `TripScheduler` | IllegalStateError |
| no vehicle or driver on two EN_ROUTE trips at once (checked at schedule and at start) | `TripScheduler` | IllegalStateError |
| only trips the scheduler tracks can be started/completed (no way around the rule above) | `TripScheduler._require_tracked` | ValidationError |

Decision for the demo script ("wrong licence / too many violations -> ValidationError or IllegalStateError"):
an ineligible driver is **IllegalStateError**, because the driver's data is valid - the current situation just forbids it.
Validation always runs *before* the base class takes an id, so a rejected object never wastes an id number.

## 4. Inheritance and reuse (Milestone 3)
`Route` and `Trip` both extend `Entity` and `Describable` from `bfl.core.base`.
- **`Entity` provides:** the auto-incremented id (per `_id_scope`), `id`, equality and hashing by `(scope, id)`, `__repr__`, and `to_dict`/`from_dict` hooks.
- **`Describable` provides:** the abstract `describe()` every domain object must implement.
- **Subclasses add:** the route data; the trip data, state machine and rules. Nothing from the base is re-implemented.

**One inheritance risk and how I avoided it:** `Entity.__init__` hands out the next id as soon as it runs. If a subclass calls
`super().__init__()` first and validates afterwards, every rejected trip leaves a hole in the id sequence (ids no longer match
"number of trips"), and equality by id can then confuse two different objects. I validate every argument first and call
`super().__init__(trip_id)` last; the test `test_failed_trip_does_not_consume_an_id` proves it.
(Both bases are stateless abstract classes, so multiple inheritance causes no diamond problem.)

## 5. Polymorphism (Milestone 4)
- **Shared method:** `describe()` from `Describable`. One call, different behaviour per class.
- **Mixed-list demo** (`test_describe_is_polymorphic_over_mixed_list`):
  ```python
  for item in [route, trip, trip.vehicle, trip.customer, trip.driver]:
      print(item.describe())          # Route, Trip, LongDistanceTruck, Customer, Driver
  ```
- **Polymorphism inside the scheduler:** `schedule()`, `start_trip()` and `complete_trip()` never ask "what kind of vehicle is this?".
  They call the `Vehicle` interface (`is_roadworthy()`, `can_carry()`, `assign()`, `release()`) and `driver.is_eligible(vehicle.vehicle_type)`.
  `test_same_scheduler_code_path_for_every_vehicle_type` runs a long-distance truck, a short-distance truck and a tri-cycle through the same code.
- **Adding a new subclass without editing old code:** a new `Vehicle` subclass (for example a van) that implements the abstract methods works in
  `Trip` and `TripScheduler` with no change to `bfl/trips`. (Outside trips, a new `VehicleType` member in core and a licence rule in `Driver.is_eligible` are needed before any driver may drive it.)
  A new `Describable` (any class with `describe()`) can join the mixed list the same way.

## 6. Data integrity and tests (Milestone 5)
**Illegal states prevented:** going backwards or skipping a state; changing a completed trip; completing with a finish time before the start, in the future,
or with an odometer that does not increase; cargo over the vehicle's limit; an unavailable, uninsured or overdue vehicle; an ineligible driver; a vehicle or driver on two
en-route trips; starting or completing a trip the scheduler does not know; loading a saved trip whose status contradicts its odometer/finish data.
Audit: `schedule()` publishes INSERT for `"trip"`; `start`, `complete` and every edit publish UPDATE (once each); refused calls publish nothing.

**Tests** (`tests/test_trips.py`, 44 tests, no skips). Rubric names:
`test_trip_state_machine_forward_only`, `test_completed_trip_cannot_change`, `test_finish_must_be_after_start_and_not_future`,
`test_odometer_finish_must_exceed_start`, `test_cargo_cannot_exceed_vehicle_max_weight`, `test_scheduler_blocks_double_booking_vehicle_or_driver`,
`test_scheduler_rejects_ineligible_driver`, `test_complete_trip_credits_driver_wage`.
Extra tests cover route validation, audit events, atomic failures, persistence round-trips in every status, corrupt-data rejection, the queries, and the
attribute names the other modules read. Tests use real `Driver`, `Vehicle`, `Insurance` and `Customer` objects and a fixed `bfl.core.clock`.

**Run:**
```bash
pytest tests/test_trips.py -v
ruff check bfl/trips tests/test_trips.py
```

## 7. My presentation slides (2-3 slides, ~2 minutes)
**Slide 1 - A trip is a state machine (40 s)**
- Diagram: `pending --start()--> en route --complete()--> completed` (no arrows back).
- Private fields + read-only `status`, odometers, finish time: the only way to change them is `start()` / `complete()`.
- Live: complete a finished trip again -> `IllegalStateError`; finish odometer lower than start -> `ValidationError`.

**Slide 2 - Rules that span objects live in the scheduler (50 s)**
- Schedule a trip: vehicle available + roadworthy, driver eligible, nobody already en route.
- Live: schedule the same vehicle or driver again while en route -> `IllegalStateError`; a driver with too many violations -> `IllegalStateError`.
- Complete a trip -> vehicle released, driver credited `distance x 500 UGX`, audit trail shows INSERT then UPDATE.

**Slide 3 - Integrity and polymorphism (30 s)**
- One scheduler code path works for truck, short truck and tri-cycle; `describe()` over a mixed list.
- 44 tests, each rule broken on purpose to prove a test catches it.
- Design choice: validate first, then take an id; a refused action changes nothing.