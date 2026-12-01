"""Errors of the display layer (kept free of any pygame import)."""

from fly_in.core.errors import FlyInError


class DisplayError(FlyInError):
    """Raised when the graphical window cannot be shown."""
