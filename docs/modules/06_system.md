# Owner #6 - System layer

The system layer coordinates the domain objects. It does not duplicate the validation rules owned by
people, fleet, trips, logs, customers, or finance.

## 1. Classes, attributes and methods (Milestone 1)

| Class | Important attributes (private unless noted) | Public operations |
|---|---|---|
| `Company` | `name`; `_staff`, `_vehicles`, `_customers`, `_routes`, `_trips`, `_payments`, `_logs` | `add_*`, `get_*`, `staff_by_role`; read-only tuple properties |
| `AuditEntry` | frozen `audit_id`, `action`, `table`, `record_id`, `user_id`, `timestamp` | immutable value object |
| `AuditLog` | `_entries`, `_next_id`, `_bus` | `attach`, `entries`, `by_table`, `by_user`, `deletions`; `update`/`delete` reject |
| `AccessControl` | module-level `POLICY` matrix | `can`, `require`, `can_access_record` |
| `Report` | class attribute `title` | abstract `generate(company)`, shared `render(company)` |
| `RevenueReport` | title | completed revenue grouped by payment method |
| `FuelCostReport` | title | fuel cost grouped by driver |
| `TripProfitabilityReport` | title | completed trip revenue less logged direct costs |
| `MaintenanceDueReport` | title | vehicles due within the configured due-soon window |
| `JsonRepository` | `path` | `save(company)`, `load()` |
| `cli.run` | local menu state | presents fleet, trips and reports; catches domain errors |
| `load_demo_data` | none | builds the agreed validated demonstration records |

## 2. Relationships used and why (Milestone 1)

- **Aggregation:** `Company` keeps collections of staff, vehicles, customers, routes, trips, payments and
  logs. The domain objects are independent objects; the company is their registry/aggregate boundary.
- **Composition:** each `Vehicle` owns its insurance collection. A policy is attached to its vehicle.
- **Association:** a `Trip` references one customer, route, vehicle and driver; a payment references a
  trip; logs reference their staff and operational objects.
- **Inheritance:** concrete report classes inherit from abstract `Report`. `AuditEntry` is a frozen
  dataclass rather than a mutable entity.
- **Observer association:** `AuditLog` subscribes to the shared `bfl.core.events.events` bus. Domain
  modules publish events and do not import the system audit implementation.
- Multiplicities: one company manages zero or many of each aggregate collection; a trip has exactly one
  customer, route, vehicle and driver; a vehicle can have zero or many insurance policies; an audit log
  contains zero or many audit entries.

## 3. Encapsulation and validation (Milestone 2)

Collections are stored in underscore-prefixed lists and exposed as tuple snapshots:

```python
@property
def vehicles(self) -> tuple:
    return tuple(self._vehicles)
```

A caller can inspect the returned tuple but cannot append/remove items from the company's internal
collection. Add methods validate object type, reject duplicate records, enforce uniqueness, then publish
an INSERT event.

Rules include: non-empty company name; correct domain type for each collection; unique staff email and
phone, driver licence number, vehicle plate and VIN, customer email and phone, and insurance policy
number; valid role values for `staff_by_role`; missing `get_*` IDs raise `ValidationError`. Audit entries
are frozen and the log rejects both update and delete operations with `IllegalStateError`.

## 4. Inheritance and reuse (Milestone 3)

`Report` supplies the shared `render(company)` implementation and requires subclasses to implement
`generate(company)`. Each subclass contributes a different report dataset and title. One inheritance
risk is placing unrelated vehicle-specific fields/behaviour in the base `Vehicle`; the project avoids
that by keeping the common vehicle contract small and overriding type-specific methods in truck and
tri-cycle subclasses.

## 5. Polymorphism (Milestone 4)

The common method is `generate(company)`. The CLI (or a caller) can hold a mixed `list[Report]` and
call `generate`/`render` without checking concrete report types:

```python
reports = [RevenueReport(), FuelCostReport(),
           TripProfitabilityReport(), MaintenanceDueReport()]
for report in reports:
    print(report.render(company))
```

To add a report, subclass `Report`, set `title`, and implement `generate`; existing report classes and
the loop do not need modification (open/closed principle).

## 6. Data integrity and tests (Milestone 5)

The layer prevents duplicate registry entries and duplicate unique identifiers, prevents external
mutation of collections, prevents audit-history edits, checks role/resource permissions, and rebuilds
persisted entities through constructors so their field validation is applied again.

Run from the repository root:

```bash
python -m pytest -q
python main.py
```

System tests cover immutable audit entries, append-only audit behaviour, event observation, the access
matrix, company uniqueness, JSON save/load with stable IDs, and polymorphic report generation. The full
suite also covers the other domain modules and their state transitions.

## 7. Presentation slides (2-3 slides, about 2 minutes)

**Slide 1 - System architecture and encapsulation (40 seconds)**
- `Company` is the aggregate boundary; callers use add/get methods.
- Collections are exposed as tuples; uniqueness is enforced centrally.
- Relationships: aggregation to domain collections, composition from vehicle to insurance.

**Slide 2 - Audit and authorization (40 seconds)**
- Domain objects publish events to the shared event bus.
- `AuditLog` observes those events and stores frozen, append-only entries.
- `AccessControl` checks role, action and resource; ownership checks restrict driver/customer records.

**Slide 3 - Reports and persistence (40 seconds)**
- Four report subclasses implement `generate(company)` polymorphically.
- JSON persistence stores IDs for references and reconstructs objects in dependency order.
- Demonstrate a save/load round trip and run all reports through one loop.
