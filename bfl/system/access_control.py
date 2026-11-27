"""OWNER #6 - SYSTEM LAYER.  File: AccessControl (the OOP version of your DB user roles / views).

  * POLICY maps Role -> {resource: {Action, ...}}  e.g. DRIVER can READ 'trip' (own only), MECHANIC can
    READ/CREATE 'maintenance', FINANCE can READ 'payment', AUDITOR can READ 'audit_log' only, ADMIN everything.
    Base it on the 35 views in views.sql (v_driver_*, v_mech_*, v_fin_*, v_audit_*, v_cust_*).
  * can(role, action, resource) -> bool
  * require(role, action, resource) -> None or raises PermissionDenied
  * "own records only" rule: can_access_record(actor, record) (driver sees own trips, customer own payments)
"""
from __future__ import annotations

from bfl.core.enums import Action, Role

POLICY: dict = {}  # TODO(#6)


class AccessControl:
    def can(self, role: Role, action: Action, resource: str) -> bool:
        raise NotImplementedError("TODO #6")

    def require(self, role: Role, action: Action, resource: str) -> None:
        raise NotImplementedError("TODO #6")

    def can_access_record(self, actor, record) -> bool:
        raise NotImplementedError("TODO #6")
