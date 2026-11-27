"""Agreed rule: bad DATA -> ValidationError. Bad TRANSITION/STATE -> IllegalStateError."""


class BFLError(Exception):
    """Base class for every error this system raises on purpose."""


class ValidationError(BFLError, ValueError):
    """A value is invalid (empty name, negative amount, bad plate format...)."""


class IllegalStateError(BFLError):
    """An action is not allowed in the object's current state (reopening a completed trip...)."""


class PermissionDenied(BFLError):
    """The acting role is not allowed to perform this action."""
