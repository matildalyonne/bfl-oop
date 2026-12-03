"""Polymorphic operational reports over the in-memory Company aggregate."""
from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import timedelta
from bfl.core import clock
from bfl.core.enums import PaymentStatus, TripStatus
from bfl.core.constants import MAINTENANCE_DUE_SOON_DAYS
from bfl.finance.payment_service import PaymentService

class Report(ABC):
    title = "Report"
    @abstractmethod
    def generate(self, company) -> dict: ...
    def render(self, company):
        data=self.generate(company)
        lines=[self.title, "="*len(self.title)]
        if not data: return "\\n".join(lines+["No records."])
        for key,value in data.items():
            lines.append(f"{key}:")
            if isinstance(value, dict):
                lines.extend(f"  {k}: {v}" for k,v in value.items())
            elif isinstance(value, (list,tuple)):
                lines.extend(f"  - {item}" for item in value)
            else: lines.append(f"  {value}")
        return "\\n".join(lines)

class RevenueReport(Report):
    title="Revenue summary"
    def generate(self, company):
        totals=defaultdict(int)
        for p in company.payments:
            if p.status is PaymentStatus.COMPLETED: totals[p.method.value]+=p.amount
        return {"completed_payments_ugx":dict(totals),"total_ugx":sum(totals.values())}

class FuelCostReport(Report):
    title="Fuel costs"
    def generate(self, company):
        logs=[x for x in company.logs if hasattr(x,"total_cost")]
        by_driver=defaultdict(int)
        for x in logs: by_driver[x.driver.full_name]+=x.total_cost
        return {"by_driver_ugx":dict(by_driver),"total_ugx":sum(x.total_cost for x in logs),
                "entries":len(logs)}

class TripProfitabilityReport(Report):
    title="Trip profitability"
    def generate(self, company):
        payments=PaymentService(list(company.payments))
        rows=[]
        for trip in company.trips:
            if trip.status is not TripStatus.COMPLETED: continue
            revenue=payments.total_paid(trip)
            costs=sum(x.cost() for x in company.logs if getattr(x,"trip",None) is trip)
            rows.append({"trip_id":trip.id,"revenue_ugx":revenue,"direct_costs_ugx":costs,
                         "profit_ugx":revenue-costs})
        return {"trips":rows,"total_profit_ugx":sum(x["profit_ugx"] for x in rows)}

class MaintenanceDueReport(Report):
    title="Maintenance due"
    def generate(self, company):
        today=clock.today(); cutoff=today+timedelta(days=MAINTENANCE_DUE_SOON_DAYS)
        due=[]
        for v in company.vehicles:
            date=getattr(v,"next_maintenance_due",None)
            if date is not None and date <= cutoff:
                due.append({"vehicle":v.number_plate,"due_date":date.isoformat(),
                            "overdue":date < today})
        return {"vehicles":due,"count":len(due)}
