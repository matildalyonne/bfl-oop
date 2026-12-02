"""OWNER #3 - TRIPS & DISPATCH.  File: Route.

RULES TO ENFORCE:
  * name, inspection_point non-empty; stop_overs >= 0
  * distance_km > 0   (ASSUMPTION: not in the DB, but pricing needs it - see docs/assumptions.md)

Route - a named journey template (e.g. 'Kampala - Gulu') that trips are booked against.
Encapsulation: every field is private (``_name`` ...) and exposed through a read-only property;
a route never changes after it is created, so quotes based on ``distance_km`` stay stable.
"""
from __future__ import annotations

from bfl.core.base import Describable, Entity
from bfl.core.exceptions import ValidationError
from bfl.core.validators import require_non_empty, require_non_negative, require_positive


def require_whole_number(value, field: str = "value") -> int:
    """Return ``value`` if it is a real int (not a float, not a bool), else raise ValidationError.

    The shared validators accept floats; money, distances and odometers in BFL are whole numbers.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be a whole number.")
    return value


class Route(Entity, Describable):
    """A route with its length, number of stop-overs and inspection point."""

    _id_scope = "route"

    def __init__(self, *, name: str, distance_km: int, stop_overs: int,
                 inspection_point: str, route_id: int | None = None) -> None:
        # Validate everything first so a bad route never consumes an auto-increment id.
        name = require_non_empty(name, "route name")
        inspection_point = require_non_empty(inspection_point, "inspection point")
        distance_km = require_positive(require_whole_number(distance_km, "distance"), "distance")
        stop_overs = require_non_negative(require_whole_number(stop_overs, "stop-overs"),
                                          "stop-overs")
        if route_id is not None:
            require_positive(require_whole_number(route_id, "route id"), "route id")
        super().__init__(route_id)
        self._name = name
        self._distance_km = distance_km
        self._stop_overs = stop_overs
        self._inspection_point = inspection_point

    # --- read-only properties --------------------------------------------------------------
    @property
    def name(self) -> str:
        """Route name."""
        return self._name

    @property
    def distance_km(self) -> int:
        """Length of the route in whole kilometres (always > 0). Used by pricing."""
        return self._distance_km

    @property
    def stop_overs(self) -> int:
        """Number of planned stop-overs (0 or more)."""
        return self._stop_overs

    @property
    def inspection_point(self) -> str:
        """Where cargo is inspected on this route."""
        return self._inspection_point

    # --- behaviour -------------------------------------------------------------------------
    def describe(self) -> str:
        """One-line description of the route."""
        return (f"Route #{self.id}: {self._name}, {self._distance_km} km, "
                f"{self._stop_overs} stop-over(s), inspection at {self._inspection_point}")

    def to_dict(self) -> dict:
        """Plain-data form used by the JSON repository."""
        return {
            "id": self.id,
            "name": self._name,
            "distance_km": self._distance_km,
            "stop_overs": self._stop_overs,
            "inspection_point": self._inspection_point,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Route:
        """Rebuild a route; validation runs again, so a corrupt file cannot load."""
        try:
            return cls(
                name=data["name"],
                distance_km=data["distance_km"],
                stop_overs=data["stop_overs"],
                inspection_point=data["inspection_point"],
                route_id=data.get("id"),
            )
        except KeyError as exc:
            raise ValidationError(f"Missing field in route data: {exc}") from None