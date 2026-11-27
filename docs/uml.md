# UML class diagram - draft (edit together; export the final to docs/uml.png)

Paste into https://mermaid.live to view. Refine attributes/methods as modules firm up.

```mermaid
classDiagram
  class Staff { <<abstract>> -first_name -last_name -email -phone -address -date_of_appointment -dob +role() +calculate_pay() +introduce() }
  class Driver { -licence_number -licence_code -distance -medical -traffic_violations -total_wage +is_eligible() +add_violation() +credit_wage() }
  class NonDriving { <<abstract>> -branch -salary }
  class FinanceStaff
  class HRStaff
  class Mechanic
  Staff <|-- Driver
  Staff <|-- NonDriving
  NonDriving <|-- FinanceStaff
  NonDriving <|-- HRStaff
  NonDriving <|-- Mechanic

  class Vehicle { <<abstract>> -number_plate -vin -odometer -status -fuel_capacity -max_weight +assign() +release() +send_to_maintenance() +is_roadworthy() +service_interval_km() +estimated_range_km() }
  class LongDistanceTruck
  class ShortDistanceTruck
  class TriCycle
  class Insurance { -policy_number -start_date -end_date -premium_amount +is_valid_on() }
  Vehicle <|-- LongDistanceTruck
  Vehicle <|-- ShortDistanceTruck
  Vehicle <|-- TriCycle
  Vehicle "1" *-- "0..*" Insurance : owns

  class Customer { -name -location -phone -email }
  class Route { -name -distance_km -stop_overs }
  class Trip { -status -odometer_start -odometer_finish +start() +complete() }
  Trip "0..*" --> "1" Customer
  Trip "0..*" --> "1" Route
  Trip "0..*" --> "1" Vehicle
  Trip "0..*" --> "1" Driver

  class Log { <<abstract>> -timestamp +cost() +describe() }
  class FuelLog { -litres -cost_per_litre }
  class MaintenanceLog { -odometer -service_type -next_due_date }
  Log <|-- FuelLog
  Log <|-- MaintenanceLog
  Log "0..*" --> "1" Staff : logged_by
  FuelLog "0..*" --> "1" Trip
  MaintenanceLog "0..*" --> "1" Vehicle
  MaintenanceLog "0..*" --> "1" Mechanic

  class Payment { <<abstract>> -amount -status +process() +fee() +method() }
  class CashPayment
  class CardPayment
  class MobileMoneyPayment
  Payment <|-- CashPayment
  Payment <|-- CardPayment
  Payment <|-- MobileMoneyPayment
  Payment "0..*" --> "1" Trip

  class PricingStrategy { <<abstract>> +calculate() }
  PricingStrategy <|-- LongDistancePricing
  PricingStrategy <|-- ShortDistancePricing
  PricingStrategy <|-- TriCyclePricing

  class Company
  Company "1" o-- "0..*" Staff
  Company "1" o-- "0..*" Vehicle
  Company "1" o-- "0..*" Customer
  Company "1" o-- "0..*" Trip
```

## Relationship types used (write the justification in your own words)
- **Inheritance (`<|--`)**: Staff, Vehicle, Log, Payment, PricingStrategy, Report - "is-a", shared fields/behaviour in the base.
- **Composition (`*--`)**: Vehicle owns Insurance - a policy cannot exist without its vehicle.
- **Aggregation (`o--`)**: Company holds staff/vehicles/customers/trips - they exist independently of the manager.
- **Association (`-->`)**: Trip refers to Customer/Route/Vehicle/Driver; logs and payments refer to their trip/vehicle/staff.
- **Dependency**: services (TripScheduler, PaymentService, MaintenanceScheduler) use the entities; Report uses Company.
