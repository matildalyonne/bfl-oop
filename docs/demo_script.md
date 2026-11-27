# Demo script (agreed together; seed data in bfl/system/seed.py must make this run)

## Seed data
2 customers | 2 routes | 3 vehicles (one long-distance, one short-distance, one tri-cycle, all insured) |
3 drivers (one with licence for each type, one with too many violations) | 1 mechanic | 1 finance | 1 HR

## Happy path (about 3 minutes)
1. Finance creates a customer order -> scheduler schedules a trip on the long-distance truck. *(audit: INSERT trip)*
2. Start the trip -> vehicle becomes "in use". 
3. Driver logs fuel (<= tank capacity). 
4. Complete the trip with finish time + odometer -> vehicle "available", driver wage credited.
5. Customer pays part by mobile money, rest by card -> balance 0. 
6. Mechanic logs maintenance -> next due date set. 
7. Auditor opens the audit trail and the revenue report.

## Failure paths (one slide each, run live)
| Attempt | Expected |
|---|---|
| Schedule a vehicle that is already en route | IllegalStateError |
| Assign a driver with too many violations / wrong licence | ValidationError or IllegalStateError (decide) |
| Vehicle with expired insurance set to available | IllegalStateError |
| Reopen / edit a completed trip | IllegalStateError |
| Finish odometer lower than start | ValidationError |
| Fuel log for a trip that is not en route | IllegalStateError |
| Pay more than the balance | ValidationError |
| Update or delete an audit entry | IllegalStateError |
| Driver tries to read payments | PermissionDenied |

## Polymorphism moment (milestone 4)
Loop over a mixed list and call one method: `for s in staff: s.calculate_pay()` / `for p in payments: p.fee()` /
`for v in vehicles: v.service_interval_km()` / `for r in reports: r.generate(company)`.
Then show adding a NEW subclass (e.g. a new payment method) without touching existing code.
