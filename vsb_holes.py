"""Zufällig durchlöcherte Bretter: n×n, je k Felder beider Farben entfernt. Je Brett: lösbar (Matching)? Feld ohne
Nachbarn? Wie viele Knoten braucht die Suche bis zur ersten Lösung bzw. bis zum Beweis, dass es keine gibt?"""

from __future__ import annotations

from typing import NamedTuple, Sequence

from vsb_board import isolated_cells, random_holes
from vsb_core import solve
from vsb_graph import has_perfect_matching
from vsb_rng import SplitMix64


class Board(NamedTuple):
    solvable: bool
    isolated: bool        # mindestens ein freies Feld ohne Nachbarfeld
    nodes: int
    aborted: bool         # Knotenbudget erreicht: nicht entschieden


def examine(puzzle, node_budget: int) -> Board:
    """Ein Brett: die Suche (Standardregel) bis zur ersten Lösung; Lösbarkeit unabhängig über das Matching."""
    result = solve(puzzle.problem, first_only=True, node_budget=node_budget)
    solvable = has_perfect_matching(puzzle.cells)
    if not result.aborted and (result.solutions > 0) != solvable:
        raise AssertionError("Suche und Matching widersprechen sich")
    return Board(solvable, bool(isolated_cells(puzzle.cells)), result.nodes, result.aborted)


def hole_series(n: int, k: int, seed: int, count: int, node_budget: int) -> tuple[Board, ...]:
    """`count` Bretter aus einem gemeinsamen Zufallsstrom (SplitMix64 mit `seed`)."""
    rng = SplitMix64(seed)
    return tuple(examine(random_holes(n, k, rng), node_budget) for _ in range(count))


def board_number(n: int, k: int, seed: int, number: int):
    """Das Brett Nummer `number` (ab 0) derselben Folge."""
    rng = SplitMix64(seed)
    puzzle = random_holes(n, k, rng)
    for _ in range(number):
        puzzle = random_holes(n, k, rng)
    return puzzle


def median_upper(values: Sequence[int]) -> int | None:
    """Mittlerer Wert (bei gerader Zahl der obere der beiden mittleren), None ohne Werte."""
    ordered = sorted(values)
    return ordered[len(ordered) // 2] if ordered else None


class Split(NamedTuple):
    count: int
    unsolvable: int
    unsolvable_isolated: int     # davon mit Feld ohne Nachbarn
    rest_median: int | None      # Knoten der übrigen unlösbaren Bretter
    rest_max: int | None
    solvable: int
    solvable_median: int | None  # Knoten bis zur ersten Lösung
    solvable_max: int | None
    aborted: int


def split(boards: Sequence[Board]) -> Split:
    """Zerlegt eine Serie; abgebrochene Bretter zählen nur unter `aborted`."""
    done = [b for b in boards if not b.aborted]
    unsolvable = [b for b in done if not b.solvable]
    rest = [b.nodes for b in unsolvable if not b.isolated]
    solved = [b.nodes for b in done if b.solvable]
    return Split(len(boards), len(unsolvable), sum(b.isolated for b in unsolvable), median_upper(rest),
                 max(rest, default=None), len(solved), median_upper(solved), max(solved, default=None),
                 len(boards) - len(done))
