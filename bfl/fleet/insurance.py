"""OWNER #2 - FLEET.  File: Insurance.

RULES TO ENFORCE:
  * policy_number: 5 letters + 4 digits (validators.require_policy_number)
  * premium_amount > 0; insurer non-empty
  * end_date > start_date
  * is_valid_on(date) -> bool  (start <= date <= end)
RELATIONSHIP: a Vehicle OWNS its policies (composition) - Insurance cannot exist without a vehicle.
"""
from __future__ import annotations

from datetime import date

from bfl.core.base import Entity


class Insurance(Entity):
    _id_scope = "insurance"

    def __init__(self, *, vehicle, insurer: str, policy_number: str, start_date: date,
                 end_date: date, premium_amount: int, policy_id: int | None = None) -> None:
        super().__init__(policy_id)
        # TODO(#2): validate + store; then call vehicle.add_insurance(self)
        raise NotImplementedError("TODO #2")

    def is_valid_on(self, on_date: date | None = None) -> bool:
        raise NotImplementedError("TODO #2")
