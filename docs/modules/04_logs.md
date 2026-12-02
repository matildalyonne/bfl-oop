# Owner #4 - Logs
Classes: Log, FuelLog, MaintenanceLog, MaintenanceScheduler
# Owner #4 - Logs
Classes: Log, FuelLog, MaintenanceLog, MaintenanceScheduler

## 1. Classes, attributes, methods (Milestone 1)
(table or list; include visibility)

## 2. Relationships used and why (Milestone 1)
(inheritance / association / aggregation / composition, with multiplicities)

## 3. Encapsulation and validation (Milestone 2)
(one code excerpt showing private attribute + controlled access; list of validation rules)

## 4. Inheritance and reuse (Milestone 3)
(what the base class provides, what subclasses add; ONE inheritance risk and how you avoided it)

## 5. Polymorphism (Milestone 4)
(the shared method, the mixed-list demo, how to add a new subclass without editing old code)

## 6. Data integrity and tests (Milestone 5)
(illegal states prevented, test names, how to run them)

## 7. My presentation slides (2-3 slides, ~2 minutes)

## 1. Classes, attributes, methods (Milestone 1)
| Class | Key attributes | Methods |
|---|---|---|
| `Log` | Private `_timestamp: datetime`, `_logged_by: Staff`, inherited `_id: int` | `timestamp`, `logged_by`, abstract `cost()`, inherited `describe()` contract |
| `FuelLog` | Private `_trip`, `_driver`, `_litres`, `_cost_per_litre` | `trip`, `driver`, `litres`, `cost_per_litre`, `total_cost`, `cost()`, `describe()` |
| `MaintenanceLog` | Private `_vehicle`, `_mechanic`, `_odometer`, `_service_type`, `_cost_amount`, `_next_due_date`, `_driver` | Vehicle/mechanic/odometer/service getters, `next_due_date`, `cost()`, `describe()` |
| `MaintenanceScheduler` | Private `_logs: list[MaintenanceLog]` | `start_service()`, `complete_service()`, `overdue()`, `due_soon()`, `next_due_after()`, `history()`, `total_cost()` |

The ID attributes are inherited from `Entity`. Public behaviour is exposed through read-only properties or methods; internal values use private underscore-prefixed attributes.

## 2. Relationships used and why (Milestone 1)
| Relationship | Multiplicity | Why |
|---|---:|---|
| `Log` is a base class of `FuelLog` | 1 base -> 0..* subclasses | Shares timestamps, staff logging and ID behaviour. |
| `Log` is a base class of `MaintenanceLog` | 1 base -> 0..* subclasses | Reuses the common log contract and polymorphic `cost()` method. |
| `FuelLog` -> `Trip` | 0..* -> 1 | A fuel entry belongs to one trip. |
| `FuelLog` -> `Driver` | 0..* -> 1 | Records the driver who received or supplied the fuel. |
| `MaintenanceLog` -> `Vehicle` | 0..* -> 1 | A maintenance entry belongs to one vehicle. |
| `MaintenanceLog` -> `Mechanic` | 0..* -> 1 | A maintenance entry identifies the mechanic who performed the work. |
| `MaintenanceScheduler` -> `MaintenanceLog` | 1 -> 0..* | The scheduler stores and queries completed maintenance logs. |

These are associations rather than composition: a vehicle or trip can exist independently of a log, and removing a scheduler should not delete its associated domain objects.

## 3. Encapsulation and validation (Milestone 2)
For example, `MaintenanceLog` stores all values privately and exposes them through properties:

```python
@property
def cost_amount(self) -> int:
    return self._cost_amount

def cost(self) -> int:
    return self._cost_amount
```

Validation rules include:
- `logged_by` must be a `Staff` object.
- Timestamps default to `clock.now()` and cannot carry a timezone.
- Log IDs must be positive whole numbers.
- Fuel litres and cost per litre must be positive whole numbers.
- Fuel can be logged only when the trip is `EN_ROUTE`, and the supplied driver must match the trip driver.
- Fuel litres cannot exceed the trip vehicle's fuel capacity.
- Maintenance odometer and cost must be non-negative whole numbers.
- Maintenance service type must be non-empty.
- Maintenance vehicle and mechanic must be real `Vehicle` and `Mechanic` objects.
- A maintenance next due date must be after the log timestamp's date.
- Scheduler logs and vehicles must be of the expected types.

## 4. Inheritance and reuse (Milestone 3)
`Log` provides the shared `_id` scope, default/logged timestamp, read-only `timestamp` and `logged_by`, and inheritance from `Entity` and `Describable`. `FuelLog` adds fuel-specific data and derived fuel cost. `MaintenanceLog` adds vehicle, mechanic, odometer, service, cost and next-due-date information.

The main inheritance risk is making every log assume the fields or behaviour of only one log subtype. We avoid this by keeping only genuinely shared behaviour in `Log` and implementing subtype-specific state and `cost()`/`describe()` behaviour in `FuelLog` and `MaintenanceLog`.

## 5. Polymorphism (Milestone 4)
`FuelLog` and `MaintenanceLog` both implement the shared `cost()` and `describe()` methods. A mixed list can therefore be processed without checking the subtype:

```python
logs = [fuel_log, maintenance_log]
costs = [log.cost() for log in logs]
descriptions = [log.describe() for log in logs]
```

Fuel cost is derived as `litres * cost_per_litre`; maintenance cost returns `_cost_amount`. Adding a new log subtype requires implementing `cost()` and `describe()` in the new subclass, without changing existing list-processing code.

## 6. Data integrity and tests (Milestone 5)
Data integrity rules prevent negative mileage and costs, invalid timezone timestamps, invalid staff/mechanic/vehicle references, fuel logs outside `EN_ROUTE` trips, mismatched fuel-log drivers, fuel capacity overflow, and maintenance due dates that do not follow the log date.

The tests in `tests/test_logs.py` cover:
- `test_fuel_log_only_for_en_route_trip`
- `test_fuel_log_driver_must_match_trip`
- `test_fuel_litres_cannot_exceed_capacity`
- `test_total_cost_is_derived`
- `test_maintenance_log_updates_vehicle_next_due`
- `test_overdue_and_due_soon`
- `test_polymorphic_cost_and_describe_over_mixed_logs`

Run the logs tests with `py -m pytest -q tests/test_logs.py` or the complete suite with `py -m pytest -q`.

## 7. My presentation slides (2-3 slides, ~2 minutes)

### Slide 1 - Structure
- Explain `Log -> FuelLog / MaintenanceLog`.
- Highlight shared timestamp, logged-by staff and entity ID behaviour.
- Show the vehicle/trip/driver/mechanic associations.

### Slide 2 - Encapsulation and polymorphism
- Show the private `_cost_amount` property or derived `FuelLog.total_cost`.
- Demonstrate `cost()`/`describe()` across a mixed log list.
- Explain how validation prevents invalid domain state.

### Slide 3 - Scheduler and verification
- Explain scheduling, completion, overdue/due-soon queries, history and cost totals.
- Mention the fixed-clock support and event publication.
- End with the test result: 85 passed, 16 skipped.
