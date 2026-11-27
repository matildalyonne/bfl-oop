"""OWNER #6 - SYSTEM LAYER.  File: JsonRepository.

  * save(company) writes data/bfl.json using each entity's to_dict()
  * load() -> Company rebuilds objects through their from_dict() so VALIDATION RUNS ON LOAD too
  * all owners implement to_dict/from_dict on their own classes; you only orchestrate
  * keep ids stable across save/load (Entity accepts entity_id)
"""
from __future__ import annotations


class JsonRepository:
    def __init__(self, path: str = "data/bfl.json") -> None:
        raise NotImplementedError("TODO #6")

    def save(self, company) -> None:
        raise NotImplementedError("TODO #6")

    def load(self):
        raise NotImplementedError("TODO #6")
