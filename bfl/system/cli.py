"""Role-aware command-line interface; all domain errors are shown without crashing."""
from bfl.core.enums import Role, Action
from bfl.core.exceptions import BFLError
from .access_control import AccessControl
from .reports import RevenueReport,FuelCostReport,TripProfitabilityReport,MaintenanceDueReport

def run(company):
    acl=AccessControl()
    reports=[RevenueReport(),FuelCostReport(),TripProfitabilityReport(),MaintenanceDueReport()]
    print(f"\\n{company.name} Fleet & Logistics")
    raw=input("Role (driver/mechanic/finance/hr/auditor/customer/admin): ").strip()
    try: role=Role.parse(raw)
    except BFLError as exc:
        print(f"Error: {exc}"); return
    actor=None
    if role not in (Role.ADMIN,Role.AUDITOR):
        candidates=company.staff_by_role(role) if role is not Role.CUSTOMER else list(company.customers)
        if candidates:
            for i,obj in enumerate(candidates,1): print(f"{i}. {getattr(obj,'full_name',getattr(obj,'name',str(obj)))}")
            selected=input("Select your record number: ").strip()
            if selected.isdigit() and 1<=int(selected)<=len(candidates): actor=candidates[int(selected)-1]
    while True:
        options=[]
        if acl.can(role,Action.READ,"vehicle"): options.append(("1","Fleet","vehicle"))
        if acl.can(role,Action.READ,"trip"): options.append(("2","Trips","trip"))
        if acl.can(role,Action.READ,"report") or acl.can(role,Action.READ,"revenue_report"): options.append(("3","Reports","report"))
        options.append(("0","Exit",None))
        print("\\n"+"  ".join(f"{key}. {label}" for key,label,_ in options))
        choice=input("Select: ").strip()
        if choice=="0": return
        try:
            match=next((item for item in options if item[0]==choice),None)
            if not match: print("That option is not available for this role."); continue
            resource=match[2]
            if resource=="vehicle":
                for v in company.vehicles: print(v.describe(),"-",v.status.value)
            elif resource=="trip":
                for t in company.trips:
                    if acl.can_access_record(actor,t): print(t.describe())
            elif resource=="report":
                available=reports if role in (Role.ADMIN,Role.AUDITOR) else reports[:1]
                for i,r in enumerate(available,1): print(f"{i}. {r.title}")
                selected=input("Report number: ").strip()
                if selected.isdigit() and 1<=int(selected)<=len(available):
                    print(available[int(selected)-1].render(company))
        except BFLError as exc:
            print(f"Error: {exc}")
