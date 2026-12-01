"""Command line interface of the Fly-in simulator."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional, Sequence

from fly_in.checking.output_checker import OutputChecker
from fly_in.core.errors import FlyInError
from fly_in.core.settings import ASSETS_DIR
from fly_in.core.timetable import Schedule
from fly_in.display.base import Display
from fly_in.display.console import ConsoleRenderer
from fly_in.display.errors import DisplayError
from fly_in.loading.map_catalog import MapCatalog
from fly_in.loading.map_reader import MapReader
from fly_in.network.topology import Network
from fly_in.routing.fleet_planner import FleetPlanner


class Application:
    """Reads a map, schedules the drones and shows the simulation."""

    def __init__(self) -> None:
        """Build the argument parser."""
        self._arg_parser = self._build_arg_parser()

    @staticmethod
    def _build_arg_parser() -> argparse.ArgumentParser:
        """Return the argument parser."""
        parser = argparse.ArgumentParser(
            prog="fly-in",
            usage="python3 main.py [map] [--no-gui]",
            description="Route a fleet of drones from start to end.",
        )
        parser.add_argument(
            "map", nargs="?", default=None,
            help="path of the map file (omit it to choose from a list)",
        )
        parser.add_argument(
            "--no-gui", action="store_true",
            help="text output only, do not open the window",
        )
        return parser

    @staticmethod
    def _use_color() -> bool:
        """Use colors only on a terminal, and never when NO_COLOR is set."""
        return "NO_COLOR" not in os.environ and sys.stdout.isatty()

    @staticmethod
    def _make_window(
        graph: Network, schedule: Schedule, nb_drones: int
    ) -> Display:
        """Build the optional pygame window (pygame must be installed)."""
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        try:
            from fly_in.display.window import WindowRenderer
        except ImportError as exc:
            raise DisplayError(
                "pygame is not installed (run: pip install pygame)"
            ) from exc
        return WindowRenderer(graph, schedule, nb_drones, ASSETS_DIR)

    def _show_window(
        self, graph: Network, schedule: Schedule, nb_drones: int
    ) -> None:
        """Open the window when running in a terminal.

        The text output has already been printed, so a missing pygame or
        display only produces a warning.
        """
        if not sys.stdout.isatty():
            return
        try:
            self._make_window(graph, schedule, nb_drones).run()
        except DisplayError as exc:
            sys.stderr.write(f"Warning: no window shown ({exc})\n")

    def _select_map(self, given: Optional[str]) -> Optional[str]:
        """Return the map to use: the given one or a choice from a list."""
        if given is not None:
            return given
        if not sys.stdin.isatty():
            self._arg_parser.error(
                "the map file is required (or run in a terminal to choose)"
            )
        return MapCatalog().choose()

    def run(self, argv: Optional[Sequence[str]] = None) -> int:
        """Run the program and return the process exit code."""
        args = self._arg_parser.parse_args(argv)
        try:
            path = self._select_map(args.map)
            if path is None:
                return 0
            data = MapReader().parse_file(path)
            schedule = FleetPlanner(data.graph, data.nb_drones).solve()
            OutputChecker(data.graph, data.nb_drones).validate(
                schedule.to_lines()
            )
            ConsoleRenderer(
                data.graph, schedule, data.nb_drones, self._use_color()
            ).run()
            if not args.no_gui:
                self._show_window(data.graph, schedule, data.nb_drones)
        except FlyInError as exc:
            sys.stderr.write(f"Error: {exc}\n")
            return 1
        except BrokenPipeError:
            return 0
        except KeyboardInterrupt:
            sys.stderr.write("Interrupted\n")
            return 130
        except Exception as exc:  # last resort: never crash with a trace
            sys.stderr.write(f"Unexpected error: {exc}\n")
            return 2
        return 0
