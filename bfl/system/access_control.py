"""Role-based authorization policy for the CLI and service boundary."""
from bfl.core.enums import Action, Role
from bfl.core.exceptions import PermissionDenied

# Resource/action matrix distilled from the module responsibilities and role views.
_POLICY_DATA = {
    Role.DRIVER: {"trip": {Action.READ, Action.UPDATE}, "fuel_log": {Action.READ, Action.CREATE},
                  "vehicle": {Action.READ}, "route": {Action.READ}},
    Role.MECHANIC: {"vehicle": {Action.READ}, "maintenance": {Action.READ, Action.CREATE},
                    "maintenance_log": {Action.READ, Action.CREATE}},
    Role.FINANCE: {"customer": {Action.READ, Action.CREATE, Action.UPDATE},
                   "trip": {Action.READ}, "payment": {Action.READ, Action.CREATE},
                   "revenue_report": {Action.READ}, "fuel_report": {Action.READ}, "report": {Action.READ}},
    Role.HR: {"staff": {Action.READ, Action.CREATE, Action.UPDATE}},
    Role.AUDITOR: {"audit_log": {Action.READ}, "report": {Action.READ}},
    Role.CUSTOMER: {"trip": {Action.READ}, "payment": {Action.READ}, "route": {Action.READ}},
}
POLICY = {role: {resource: frozenset(actions) for resource, actions in resources.items()}
          for role, resources in _POLICY_DATA.items()}

class AccessControl:
    def can(self, role, action, resource):
        try:
            role, action = Role.parse(role), Action.parse(action)
        except Exception:
            return False
        resource = str(resource).strip().lower()
        if role is Role.ADMIN:
            return True
        return action in POLICY.get(role, {}).get(resource, ())
    def require(self, role, action, resource):
        if not self.can(role, action, resource):
            raise PermissionDenied(f"{Role.parse(role).value} cannot {Action.parse(action).value} {resource}.")
    def can_access_record(self, actor, record):
        role = getattr(actor, "role", None)
        if role is Role.ADMIN:
            return True
        if role is Role.DRIVER:
            return getattr(record, "driver", None) is actor
        if role is Role.CUSTOMER:
            return (getattr(record, "customer", None) is actor or
                    getattr(getattr(record, "trip", None), "customer", None) is actor)
        return True
