# Assumptions & agreed decisions (milestone 1 needs these written down)

## Scope
- In: everything in the 13 tables of the bfl database, modelled as objects, with a CLI. Out: real payment gateway, GUI, networking.
- Persistence: in-memory objects + JSON file (`data/bfl.json`).

## Conventions
- Money: integer UGX. Time: `bfl.core.clock`. IDs: auto-increment per hierarchy, like the DB.
- Customer is a system user (Role.CUSTOMER) but NOT a Staff subclass.

## Design decisions
| Question | Decision |
|---|---|
| Staff roles as subclasses or enum? | Subclasses: `Driver`, `NonDriving` -> `FinanceStaff`/`HRStaff`/`Mechanic` (gives polymorphism; makes "driver AND non-driving" impossible by construction) |
| `log` parent table | `Log` abstract base -> `FuelLog`, `MaintenanceLog` |
| Object references vs IDs | Objects hold references to other objects (Trip holds a Vehicle, not a vehicleID); only `to_dict()` converts to IDs |
| Where cross-object rules live | In service classes (`TripScheduler`, `PaymentService`, `MaintenanceScheduler`); single-object rules in the class itself |
| Audit | Observer pattern via `bfl.core.events`; `AuditLog` subscribes |
| Inheritance-risk answer (milestone 3) | [DECIDE] suggested: tri-cycle is not a truck, so keep `Vehicle` minimal and push type-specific behaviour into overridden methods / composition; Staff subclasses only add what differs |

## Numbers & formulas
| Item | Value |
|---|---|
| Min staff age at appointment | 18 |
| Min non-driving salary | 200,000 UGX |
| Max traffic violations to drive |  3 in last 4 weeks |
| Driver wage per km | 500 UGX |
| Licence code -> vehicle type | A/B1 -> tri-cycle, C1/C1E -> short distance, C/CE -> long distance |
| Driver distance class vs vehicle type | short->tri-cycle/short, medium->short, long->any |
| Pricing formulas (3 strategies) | per-km rate + weight surcharge + minimum charge per vehicle type |
| Payment fees | suggested: cash 0, card 2%, mobile money tiered |
| Payments allowed when | trip is completed |
| Vehicle service interval (km) | long 10,000 / short 7,500 / tri-cycle 5,000 |

## Additions not in the database (state them in the presentation)
- `Route.distance_km` (pricing needs it)
- `Vehicle.odometer` (the DB trigger writes to a column that does not exist - we model it properly)
- `Vehicle.next_maintenance_due` (cached from the latest `MaintenanceLog`)
