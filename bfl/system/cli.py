"""OWNER #6 - SYSTEM LAYER.  File: command-line menu.

  * ask who is acting (a Role + optional staff/customer), then show only what AccessControl allows
  * catch BFLError (ValidationError / IllegalStateError / PermissionDenied) and print the message - never crash
  * menu ideas: schedule trip, start trip, complete trip, log fuel, log maintenance, pay, run report, view audit
"""
from __future__ import annotations


def run(company) -> None:
    raise NotImplementedError("TODO #6")
