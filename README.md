# BFL Fleet Management - CSC2105 OOP Project (Python 3.10+)

Object-oriented rebuild of the bfl fleet database. Six members, six modules, one shared core.

## Quick  start (Do In Command Line)
```bash
git clone <repo-url> && cd bfl_oop
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest                                                  # core tests pass, everything else is skipped TODOs
```

## Who owns what
| Name | Package | Your files | Your test file |
|---|---|---|---|
| Kironde Caleb | `bfl/people` | `staff.py`, `driver.py`, `non_driving.py` | `tests/test_people.py` |
| Asango Joan | `bfl/fleet` | `vehicle.py`, `insurance.py` | `tests/test_fleet.py` |
| Piramoe Stephen | `bfl/trips` | `route.py`, `trip.py`, `scheduler.py` | `tests/test_trips.py` |
| Mbabazi Natasha | `bfl/logs` | `log.py`, `fuel_log.py`, `maintenance_log.py`, `maintenance_scheduler.py` | `tests/test_logs.py` |
| Atugonza Diana | `bfl/customers` + `bfl/finance` | `customer.py`, `pricing.py`, `payment.py`, `payment_service.py` | `tests/test_finance.py` |
| Mutebi Alveen | `bfl/system` + main.py` | `company.py`, `audit.py`, `access_control.py`, `reports.py`, `repository.py`, `seed.py`, `cli.py` | `tests/test_system.py`, `tests/test_integration.py` |

Every stub file starts with a docstring listing the rules YOU must enforce and the contract OTHERS rely on.
Search for `TODO #<your number>` to find every spot you must fill in.

## Dependency direction (no circular imports, ever)
```
core  <-  people, fleet, customers  <-  trips  <-  logs, finance  <-  system
```
A package may import only from packages to its left. Cross-module side effects (audit) go through
`bfl.core.events`, never through direct imports.

## Rules of the road
1. Work only in YOUR package and YOUR test file. Need a change in `core/` or someone else's signature? Message the group, get an OK, then PR it.
2. One branch per person (`owner1-people`, ...). `main` only changes by pull request with one reviewer.
3. All time via `bfl.core.clock`. All money is integer UGX. All checks via `bfl.core.validators`.
4. Bad data -> `ValidationError`. Illegal transition -> `IllegalStateError`. Never `print` errors from domain code.
5. Fields are private (`self._x`) with read-only properties; no public setter unless a rule says it may change.
6. Every method that creates/changes/deletes something calls `events.publish(...)`.
7. Implement `to_dict()` / `from_dict()` on your classes (the JSON repository uses them).
8. Type hints + docstrings on every public method. `ruff check .` must be clean.

## Definition of done (per module)
- [ ] Abstract base + at least 2 concrete subclasses (or the hierarchy described in your stub)
- [ ] Every rule in your stub docstrings enforced and tested
- [ ] At least one polymorphic method, demonstrated in a test over a mixed list
- [ ] No skipped tests left in your file
- [ ] `docs/modules/NN_*.md` filled in (this becomes your section of the project documentation)
- [ ] `ruff check .` clean, `pytest` green

