# Owner #1 - People
Classes: `Staff`, `Driver`, `NonDriving`, `FinanceStaff`, `HRStaff`, `Mechanic`.

## 1. Classes, attributes and methods (Milestone 1)
- `Staff` (abstract): private shared identity/contact fields; read-only `id`, names, full name, appointment date and date of birth; validated setters for email, phone and address; `introduce()`, `calculate_pay()` and `describe()`.
- `Driver`: private licence number/code, distance class, medical grade, violation count and accumulated wage; `is_eligible()`, `add_violation()`, `credit_wage()` and `calculate_pay()`.
- `NonDriving` (abstract): private branch and salary; validated salary setter and shared salary-based `calculate_pay()`.
- `FinanceStaff`, `HRStaff`, `Mechanic`: specialise `role` and `describe()`. `Mechanic` additionally has `record_job()` and a per-job pay allowance.

`-` denotes private implementation state; public properties and methods are the controlled interface.

## 2. Relationships used and why (Milestone 1)
Inheritance: `Driver` and `NonDriving` extend `Staff`; `FinanceStaff`, `HRStaff` and `Mechanic` extend `NonDriving`. This reuses employee details and ensures a person cannot be both a `Driver` and a non-driving employee through this hierarchy. No staff-to-staff association is required by this module.

## 3. Encapsulation and validation (Milestone 2)
Example: `email` is stored in `_email`; reading uses the property and assignment runs `require_email()` before changing the value. The same pattern is used for phone, address and non-driving salary. Names and branch are trimmed and non-empty; email is lower-cased and validated; phone must contain exactly 12 digits; appointment date cannot be in the future; staff must be at least 18 on appointment; date of birth is read-only. Driver licence number must contain exactly eight digits, and wage/violations cannot be negative.

## 4. Inheritance and reuse (Milestone 3)
`Staff` owns common employee identity, contact information, age/date checks and the shared introduction method. `Driver` adds driving credentials and wage/violation rules. `NonDriving` adds branch and salary, while its three concrete subclasses provide role-specific descriptions. A key inheritance risk is putting driver-only properties on every employee; this is avoided by keeping them in `Driver` and keeping non-driving salary in `NonDriving`.

## 5. Polymorphism (Milestone 4)
All staff expose `calculate_pay()` and `describe()`. A mixed list containing a `Driver`, `Mechanic` and `FinanceStaff` can call `calculate_pay()` without checking each concrete type. Each object supplies its own implementation. A new staff subtype can extend `Staff` or `NonDriving` and implement the abstract role, pay and description methods without modifying existing subclasses.

## 6. Data integrity and tests (Milestone 5)
The class hierarchy prevents a driver from also being a non-driving staff member. Read-only properties prevent direct changes to date of birth, driver wage and violation count; wage can only increase through `credit_wage()`, and violations only increase through `add_violation()`. Tests are in `tests/test_people.py`: age at appointment, future appointment, read-only DOB, email/phone validation, wage transitions, violation transitions, licence format, eligibility limit, minimum salary and polymorphic pay. Run with `pytest tests/test_people.py`.

Eligibility assumptions used by `Driver.is_eligible()`: A/B1 licences cover tri-cycles, C1/C1E cover short-distance vehicles, and C/CE cover long-distance vehicles. Short-distance drivers may operate tri-cycles or short-distance vehicles; medium-distance drivers may operate short-distance vehicles; long-distance drivers may operate any type. Medical grades A and B are accepted; C is not. Drivers with more than `MAX_VIOLATIONS` are blocked.

## 7. Presentation slides (2-3 slides, ~2 minutes)
1. **People hierarchy:** show `Staff` at the top, then `Driver` and `NonDriving`, with the three non-driving roles below.
2. **Data protection:** demonstrate validated email/phone setters, read-only DOB, wage credit and violation recording.
3. **Polymorphism:** show one mixed staff list calling `calculate_pay()` and `describe()` on each object.
