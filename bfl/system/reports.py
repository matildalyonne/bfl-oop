"""OWNER #6 - SYSTEM LAYER.  File: Report hierarchy (polymorphism: Report.generate()).

  * generate(company, ...) -> dict   (pure data)  /  render(company) -> str (printable text)
  * RevenueReport              <- v_fin_revenue_summary (completed payments by method)
  * FuelCostReport             <- v_fin_fuel_costs
  * TripProfitabilityReport    <- v_fin_trip_profitability (revenue - fuel - ...)
  * MaintenanceDueReport       <- v_mech_due_soon
  The CLI loops over a list[Report] and calls generate() without caring which kind it is.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class Report(ABC):
    title: str = "Report"

    @abstractmethod
    def generate(self, company) -> dict: ...

    def render(self, company) -> str:
        raise NotImplementedError("TODO #6")


class RevenueReport(Report):
    title = "Revenue summary"

    def generate(self, company) -> dict:
        raise NotImplementedError("TODO #6")


class FuelCostReport(Report):
    title = "Fuel costs"

    def generate(self, company) -> dict:
        raise NotImplementedError("TODO #6")


class TripProfitabilityReport(Report):
    title = "Trip profitability"

    def generate(self, company) -> dict:
        raise NotImplementedError("TODO #6")


class MaintenanceDueReport(Report):
    title = "Maintenance due"

    def generate(self, company) -> dict:
        raise NotImplementedError("TODO #6")
