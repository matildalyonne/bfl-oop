# Owner #3 - Customers

Classes: Customer

## 1\. Classes, attributes, methods (Milestone 1)

|Class|Visibility|Members|
|-|-|-|
|`Customer` (extends `Entity`, `Describable`)|private|`\\\_name`, `\\\_location`, `\\\_phone`, `\\\_email`, `\\\_nature\\\_of\\\_company`|
||inherited|`id` (auto-increment, read-only), `\\\_\\\_eq\\\_\\\_`/`\\\_\\\_hash\\\_\\\_` by id, `\\\_\\\_repr\\\_\\\_`|
||public properties|`name`, `location`, `phone`, `email`, `nature\\\_of\\\_company` (each with a validating setter)|
||public methods|`describe()`, `to\\\_dict()`, `from\\\_dict(data)` (classmethod)|
||protected|`\\\_changed()` publishes an `UPDATE` audit event after every successful setter|

`\\\_x` = private (reached only through properties); everything without an underscore is public.

## 2\. Relationships used and why (Milestone 1)

* **Inheritance:** `Customer` is an `Entity` (identity, equality, repr) and `Describable` (`describe()`). It is not a `Staff` subclass: customers never get wages or permissions, so sharing that base would be wrong.
* **Association, Trip \*-1 Customer:** a customer can book many trips, and each trip belongs to exactly one customer. A trip refers to its customer but does not own it, and the customer exists with or without trips.
* **Aggregation, Company 1-\* Customer:** the company manages customers, but a customer is an independent object that is not destroyed with the company's other data.
* **Not composition:** deleting a trip or a payment must never delete the customer, because the customer history is still needed for finance and reports.

## 3\. Encapsulation and validation (Milestone 2)

```python
@property
def phone(self) -> str:
    return self.\\\_phone

@phone.setter
def phone(self, value: str) -> None:
    self.\\\_phone = require\\\_phone(value)   # raises ValidationError, old value is kept
    self.\\\_changed()                      # publishes an UPDATE audit event
```

Nothing outside the class can write `\\\_phone` directly. A bad value raises `ValidationError` before the field changes, so a customer can never be in an invalid state. The constructor validates every field before calling `super().\\\_\\\_init\\\_\\\_()`, so a rejected customer does not use up an auto-increment id.

Validation rules:

* name and nature of company: not empty or blank
* location: format "Place, Area"
* phone: exactly 12 digits
* email: valid format, stored in lower case
* phone/email uniqueness across customers is checked by `Company` (rule spans objects, so it lives in a service)

## 4\. Inheritance and reuse (Milestone 3)

`Entity` provides the auto-increment `id`, equality and hashing by id, and `\\\_\\\_repr\\\_\\\_`. `Describable` forces every subclass to supply `describe()`. `Customer` adds only what is specific to it: its five validated fields, `describe()`, and `to\\\_dict()`/`from\\\_dict()` for the JSON repository.

**Risk:** equality by id alone could make a `Customer` equal to some other entity that happens to have the same number, so lookups in sets and dicts would mix up different types. **Avoided by:** giving `Customer` its own `\\\_id\\\_scope = "customer"`, so equality compares the scope as well as the id; `Customer #1` is never equal to `Payment #1`.

## 5\. Polymorphism (Milestone 4)

The shared method is `describe()`, defined by `Describable`. Any `Describable` can sit in one list and be called without checking its type:

```python
items = \\\[customer, cash\\\_payment, card\\\_payment]   # Customer and Payment are both Describable
for item in items:
    print(item.describe())
```

Each class returns its own text (`Customer #1: Acme Ltd (...)`, `Cash payment #1: UGX ...`). To add a new kind of record, write a new class that extends `Describable` and implements `describe()`; the loop and the existing classes do not change.

## 6\. Data integrity and tests (Milestone 5)

Illegal states prevented: empty name or company type, location without a comma, phone that is not 12 digits, malformed email, loading a corrupt or incomplete customer from JSON (validation runs again in `from\\\_dict`), and a half-changed customer after a failed setter (the old value stays).

Tests in `tests/test\\\_finance.py`:

* `test\\\_customer\\\_validation` (valid customer, every bad field rejected, failed setter leaves the old value, no ids wasted)
* `test\\\_customer\\\_setter\\\_publishes\\\_update\\\_and\\\_round\\\_trips` (audit event published, `to\\\_dict`/`from\\\_dict` round trip, missing field rejected)

Run: `pytest tests/test\\\_finance.py` and `ruff check .`

## 7\. My presentation slides (2-3 slides, \~2 minutes)

1. **What I built:** `Customer`, which extends `Entity` and `Describable`, with five private fields and validating properties (class diagram, Trip \*-1 Customer, Company 1-\* Customer).
2. **Rules and OOP ideas:** encapsulation (private fields, validating setters), validation rules (12-digit phone, email, location format), audit event on every change, and the id-scope fix for the equality risk.
3. **Demo + tests:** create a valid customer, try a bad phone and show the error, show `describe()` in a mixed list with payments, run `pytest`.



