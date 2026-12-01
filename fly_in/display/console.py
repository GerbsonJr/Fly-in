"""Colored terminal rendering of the simulation."""

from __future__ import annotations

import sys
from typing import Optional

from fly_in.core.settings import ANSI_RESET, UNLIMITED
from fly_in.network.topology import Network
from fly_in.core.plan import Move
from fly_in.core.timetable import Metrics, Schedule
from fly_in.core.zones import Zone
from fly_in.display.base import Display
from fly_in.display.palette import Palette
from fly_in.playback.replay import Replay, TurnSnapshot


class ConsoleRenderer(Display):
    """Prints the simulation as text, optionally with ANSI colors."""

    def __init__(
        self,
        graph: Network,
        schedule: Schedule,
        nb_drones: int,
        use_color: bool,
        verbose: bool = False,
    ) -> None:
        """Create a renderer.

        Args:
            graph: The network (used to find the color of each zone).
            schedule: The schedule to print.
            nb_drones: Number of drones of the map.
            use_color: Emit ANSI escape codes when True.
            verbose: Also print the map legend and the state of every turn.
        """
        self._graph = graph
        self._schedule = schedule
        self._nb_drones = nb_drones
        self._use_color = use_color
        self._verbose = verbose
        self._palette = Palette()

    def run(self) -> None:
        """Print one line per turn (plus the extras when verbose)."""
        out = sys.stdout
        if self._verbose:
            out.write(self.render_legend() + "\n\n")
        for snapshot in Replay(self._graph, self._schedule).snapshots():
            out.write(self.format_turn(snapshot) + "\n")
            if self._verbose:
                out.write(self.render_board(snapshot) + "\n")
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

    def render_legend(self) -> str:
        """Return a description of the map (zones and connections)."""
        lines = [f"Map: {self._nb_drones} drone(s)"]
        for zone in self._graph.zones:
            lines.append("  " + self._describe_zone(zone))
        for conn in self._graph.connections:
            if conn.max_link_capacity > 1:
                lines.append(
                    f"  link {conn.name} (capacity {conn.max_link_capacity})"
                )
        return "\n".join(lines)

    def render_board(self, snapshot: TurnSnapshot) -> str:
        """Return the state of zones and connections after a turn."""
        parts: list[str] = []
        for name, drones in snapshot.occupancy.items():
            zone = self._graph.zone(name)
            ids = ",".join(f"D{d}" for d in sorted(drones))
            parts.append(self.paint(f"{name}[{ids}]", zone.color))
        for name, drones in snapshot.in_flight.items():
            ids = ",".join(f"D{d}" for d in sorted(drones))
            parts.append(f"~{name}[{ids}]")
        where = "  ".join(parts) if parts else "-"
        return (
            f"    state: {where}\n"
            f"    delivered: {snapshot.delivered}/{self._nb_drones}"
        )

    @staticmethod
    def render_stats(metrics: Metrics, lower_bound: int) -> str:
        """Return the secondary metrics of the schedule."""
        return (
            f"Turns: {metrics.turns} (lower bound: {lower_bound})\n"
            f"Drones: {metrics.nb_drones}\n"
            f"Average turns per drone: {metrics.avg_turns_per_drone:.2f}\n"
            f"Total path cost: {metrics.total_path_cost}\n"
            f"Average moves per turn: {metrics.avg_moves_per_turn:.2f}\n"
            f"Max moves in a turn: {metrics.max_moves_in_a_turn}"
        )

    def _describe_zone(self, zone: Zone) -> str:
        """Return a one line description of a zone."""
        role = "start" if zone.is_start else "end" if zone.is_end else "hub"
        capacity = (
            "unlimited" if zone.capacity >= UNLIMITED else str(zone.capacity)
        )
        text = (
            f"{role:<5} {zone.name} ({zone.x},{zone.y}) "
            f"{zone.zone_type.value}, capacity {capacity}"
        )
        return self.paint(text, zone.color)
