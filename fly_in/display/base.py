"""Common interface of the ways to show a simulation."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Display(ABC):
    """Something that can show a whole simulation to the user.

    The text output and the pygame window are two implementations of
    this interface, so the application can treat both the same way.
    """

    @abstractmethod
    def run(self) -> None:
        """Show the simulation and return when it is finished."""
