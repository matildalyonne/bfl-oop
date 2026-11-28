# Owner #2 - Fleet

## 1. Classes, attributes, methods (Milestone 1)
- `Vehicle` is an abstract parent class for common vehicle data and behaviour.
- Private attributes include registration plate, brand, model, VIN, year, colour, maximum load, fuel capacity, odometer, status, next maintenance date and insurance policies.
- `LongDistanceTruck`, `ShortDistanceTruck`, and `TriCycle` are concrete subclasses.
- `Insurance` represents an insurance policy linked to a vehicle.

## 2. Relationships used and why (Milestone 1)
The three vehicle types inherit from `Vehicle` (inheritance). An `Insurance` object is linked to the vehicle it covers. The vehicle maintains a collection of its policies. This gives the system a way to check insurance before assignment.

## 3. Encapsulation and validation (Milestone 2)
Attributes are stored with leading underscores and exposed through read-only properties. Shared validators are used for registration plate, VIN, non-empty text, positive numbers, non-negative mileage, dates and enum status. Odometer is changed through trip release, not a public setter.

## 4. Inheritance and reuse (Milestone 3)
`Vehicle` holds the shared data and state-management methods. Each child implements vehicle type, service interval, estimated range and description. The inheritance risk is treating a tri-cycle as a truck; the base class is kept general and type-specific behaviour is overridden in each subclass.

## 5. Polymorphism (Milestone 4)
All vehicle subclasses provide the same methods such as `service_interval_km()` and `estimated_range_km()`. A mixed list can call these methods without checking the object's class. Adding another subclass requires implementing the abstract methods rather than modifying existing vehicle classes.

## 6. Data integrity and tests (Milestone 5)
The system validates values and prevents invalid status transitions. Vehicles require active insurance and a maintenance due date that is not in the past before assignment. Mileage cannot decrease. Tests cover normalised plate/VIN, positive load/fuel capacity, mileage increase, insurance, overdue maintenance, illegal transitions and polymorphic methods. Run `pytest -v tests/test_fleet.py`.

## 7. My presentation slides (2-3 slides, ~2 minutes)
- Slide 1: Fleet classes and their relationships: Vehicle, the three subclasses, and Insurance.
- Slide 2: Encapsulation and state transitions: validation, status, roadworthiness and mileage protection.
- Slide 3: Polymorphism and tests: service interval and range methods, plus the eight fleet tests.

### Range calculation assumption
Fuel efficiency values used in the implementation are demonstration assumptions, not values specified in the group's assumptions document: long-distance truck = 3 km/litre, short-distance truck = 5 km/litre, tri-cycle = 25 km/litre. Estimated range is fuel capacity multiplied by the respective assumed efficiency.
