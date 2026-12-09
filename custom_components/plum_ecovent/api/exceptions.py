"""Exceptions raised by the ecoNET300 client."""

from __future__ import annotations


class EcoNetError(Exception):
    """Base error."""


class EcoNetConnectionError(EcoNetError):
    """Module unreachable, timeout or malformed response."""


class EcoNetAuthError(EcoNetError):
    """Credentials rejected (HTTP 401)."""


class EcoNetWriteError(EcoNetError):
    """The controller did not accept a write."""


class EcoNetValidationError(EcoNetError):
    """A write was refused before it reached the controller."""
