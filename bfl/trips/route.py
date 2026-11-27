"""OWNER #3 - TRIPS & DISPATCH.  File: Route.

RULES TO ENFORCE:
  * name, inspection_point non-empty; stop_overs >= 0
  * distance_km > 0   (ASSUMPTION: not in the DB, but pricing needs it - see docs/assumptions.md)
"""
from __future__ import annotations

from bfl.core.base import Describable, Entity


class Route(Entity, Describable):
    _id_scope = "route"

    def __init__(self, *, name: str, distance_km: int, stop_overs: int,
                 inspection_point: str, route_id: int | None = None) -> None:
        super().__init__(route_id)
        # TODO(#3): validate + store; read-only properties
        raise NotImplementedError("TODO #3")

    def describe(self) -> str:
        raise NotImplementedError("TODO #3")
