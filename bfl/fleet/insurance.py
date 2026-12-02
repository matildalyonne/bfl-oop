"""Insurance policies attached to fleet vehicles."""
from __future__ import annotations

from datetime import date

from bfl.core.base import Entity
from bfl.core import clock, validators
from bfl.core.exceptions import ValidationError


class Insurance(Entity):
    """Represents insurance for a fleet vehicle."""

    _id_scope = "insurance"

    def __init__(
        self,
        *,
        vehicle,
        insurer: str,
        policy_number: str,
        start_date: date,
        end_date: date,
        premium_amount: int,
        policy_id: int | None = None,
    ) -> None:

        super().__init__(policy_id)

        self._vehicle = vehicle
        self._insurer = validators.require_non_empty(
            insurer, "insurer"
        )
        self._policy_number = validators.require_policy_number(
            policy_number
        )
        self._start_date = validators.require_date(
            start_date, "start date"
        )
        self._end_date = validators.require_date(
            end_date, "end date"
        )

        if self._end_date <= self._start_date:
            raise ValidationError(
                "End date must be after start date."
            )

        self._premium_amount = validators.require_positive(
            premium_amount, "premium amount"
        )

        # Attach policy to its vehicle
        vehicle.add_insurance(self)

    @property
    def vehicle(self):
        return self._vehicle

    @property
    def insurer(self):
        return self._insurer

    @property
    def policy_number(self):
        return self._policy_number

    @property
    def start_date(self):
        return self._start_date

    @property
    def end_date(self):
        return self._end_date

    @property
    def premium_amount(self):
        return self._premium_amount

    def is_valid_on(self, on_date: date | None = None) -> bool:
        """Check whether the policy is active on a given date."""

        on_date = validators.require_date(
            on_date or clock.today(), "date"
        )

        return self._start_date <= on_date <= self._end_date