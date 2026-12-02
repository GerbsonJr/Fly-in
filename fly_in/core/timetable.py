"""The schedule of the whole fleet."""

from __future__ import annotations

from typing import Sequence

from fly_in.core.plan import Move, Route


class Schedule:
    """The routes of all drones, grouped by simulation turn."""

    def __init__(self, routes: Sequence[Route]) -> None:
        """Store the routes ordered by drone id."""
        self._routes = sorted(routes, key=lambda route: route.drone_id)

    @property
    def routes(self) -> list[Route]:
        """Return the routes ordered by drone id."""
        return list(self._routes)

    @property
    def turns(self) -> int:
        """Return the number of simulation turns."""
        if not self._routes:
            return 0
        return max(route.arrival for route in self._routes)

    def moves_by_turn(self) -> list[list[Move]]:
        """Return the movements of each turn (index 0 is turn 1)."""
        table: list[list[Move]] = [[] for _ in range(self.turns)]
        for route in self._routes:
            for move in route.moves:
                table[move.turn - 1].append(move)
        for row in table:
            row.sort(key=lambda move: move.drone_id)
        return table

    def to_lines(self) -> list[str]:
        """Return the simulation output, one line per turn."""
        return [
            " ".join(str(move) for move in row)
            for row in self.moves_by_turn()
        ]

    def finalized(self) -> Schedule:
        """Return the equivalent schedule that is ready to be printed.

        Turns in which nothing moves are removed (every later turn comes
        one step earlier, which keeps all the rules satisfied) and the
        drones are renumbered by order of arrival, so D1 is the first one
        delivered. The drones are identical, so this changes nothing else.
        """
        shift: list[int] = []
        counter = 0
        for row in self.moves_by_turn():
            if row:
                counter += 1
            shift.append(counter)
        ordered = sorted(
            self._routes,
            key=lambda route: (
                route.arrival,
                route.moves[0].turn if route.moves else 0,
                route.drone_id,
            ),
        )
        routes: list[Route] = []
        for new_id, route in enumerate(ordered, start=1):
            moves = [
                Move(shift[m.turn - 1], new_id, m.token, m.zone, m.in_flight)
                for m in route.moves
            ]
            routes.append(
                Route(new_id, shift[route.arrival - 1], moves)
            )
        return Schedule(routes)
