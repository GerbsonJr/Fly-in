"""Colored terminal rendering of the simulation."""

from __future__ import annotations

import sys
from typing import Optional

from fly_in.core.settings import ANSI_RESET
from fly_in.network.topology import Network
from fly_in.core.plan import Move
from fly_in.core.timetable import Schedule
from fly_in.display.base import Display
from fly_in.display.palette import Palette
from fly_in.playback.replay import Replay, TurnSnapshot


class ConsoleRenderer(Display):
    """Prints the simulation as text, optionally with ANSI colors."""

    def __init__(
        self,
        graph: Network,
        schedule: Schedule,
        use_color: bool,
    ) -> None:
        """Create a renderer.

        Args:
            graph: The network (used to find the color of each zone).
            schedule: The schedule to print.
            use_color: Emit ANSI escape codes when True.
        """
        self._graph = graph
        self._schedule = schedule
        self._use_color = use_color
        self._palette = Palette()

    def run(self) -> None:
        """Print one line per turn."""
        out = sys.stdout
        for snapshot in Replay(self._graph, self._schedule).snapshots():
            out.write(self.format_turn(snapshot) + "\n")
        out.flush()

    def paint(self, text: str, color: Optional[str]) -> str:
        """Color ``text``; without a color the text is unchanged."""
        if not self._use_color:
            return text
        code = self._palette.ansi(color)
        if code is None:
            return text
        return f"\033[{code}m{text}{ANSI_RESET}"

    def format_move(self, move: Move) -> str:
        """Return ``D<ID>-<target>`` painted with the destination color."""
        zone = self._graph.zone(move.zone)
        return self.paint(str(move), zone.color)

    def format_turn(self, snapshot: TurnSnapshot) -> str:
        """Return the output line of a turn."""
        return " ".join(self.format_move(m) for m in snapshot.moves)
