"""Bretter als exakte Überdeckung (nur Standardbibliothek): jedes Feld ist ein primäres Item, jede Dominolage eine Option.

Felder werden spaltenweise nummeriert, je Feld erst die Option nach unten, dann die nach rechts (`vsb_instanzen.domino`).
Jede Funktion ist eine Regel mit expliziten Ein- und Ausgaben."""

from __future__ import annotations

from typing import Iterable, Sequence

from vsb_core import Problem
from vsb_instanzen import Puzzle, domino, renumber_items
from vsb_rng import SplitMix64

Cell = tuple  # (Zeile, Spalte), ab 0


def color(cell: Cell) -> int:
    """Schachbrettfarbe eines Feldes: 0 oder 1."""
    return (cell[0] + cell[1]) % 2


def color_counts(cells: Iterable[Cell]) -> tuple[int, int]:
    """Zahl der Felder je Farbe (0, 1)."""
    ones = total = 0
    for cell in cells:
        ones += color(cell)
        total += 1
    return total - ones, ones


def neighbors(cell: Cell, present) -> list[Cell]:
    """Die vorhandenen Nachbarfelder (oben, unten, links, rechts); `present` ist eine Menge."""
    r, c = cell
    return [other for other in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if other in present]


def isolated_cells(cells: Sequence[Cell]) -> list[Cell]:
    """Felder ohne vorhandenes Nachbarfeld (auf ihnen liegt kein Domino)."""
    present = set(cells)
    return [cell for cell in cells if not neighbors(cell, present)]


# ------------------------------------------------------------------------------------------------------------ Bretter

def mutilated(n: int) -> Puzzle:
    """n×n-Brett ohne die Ecken oben links und unten rechts; beide haben dieselbe Farbe."""
    if n < 2:
        raise ValueError("ein Brett braucht mindestens 2×2 Felder")
    return domino(n, n, ((0, 0), (n - 1, n - 1)))


def mixed_corners(n: int) -> Puzzle:
    """n×n-Brett ohne die beiden oberen Ecken; bei geradem n haben sie verschiedene Farben."""
    if n < 2 or n % 2:
        raise ValueError("n muss gerade und mindestens 2 sein")
    return domino(n, n, ((0, 0), (0, n - 1)))


def cut_rectangle(rows: int, cols: int) -> Puzzle:
    """Rechteck mit gerader Feldzahl ohne zwei Ecken (bzw. eine Ecke und ein Randfeld) derselben Farbe: oben links und,
    wenn die Ecke unten rechts dieselbe Farbe hat, diese, sonst das Feld links daneben."""
    if rows < 2 or cols < 2 or rows * cols % 2:
        raise ValueError("gefragt ist ein Rechteck mit gerader Feldzahl und Seiten ab 2")
    second = (rows - 1, cols - 1) if (rows + cols) % 2 == 0 else (rows - 1, cols - 2)
    return domino(rows, cols, ((0, 0), second))


def corridor_boards(n: int, balanced_each: bool = False, corridor: bool = True) -> Puzzle:
    """„Zwei Bretter mit Flur“: links und rechts je ein n×n-Brett, dazwischen zwei leere Spalten, verbunden durch zwei
    Flurfelder in der Zeile n // 2. Ohne `balanced_each` fehlen links zwei Ecken der Farbe 0 und rechts zwei Ecken der
    Farbe 1 (insgesamt ausgeglichen); mit `balanced_each` fehlt jedem Brett je eine Ecke jeder Farbe (Kontrolle)."""
    if n < 4 or n % 2:
        raise ValueError("n muss gerade und mindestens 4 sein")
    width = 2 * n + 2
    row = n // 2
    if balanced_each:
        corners = {(0, 0), (n - 1, 0), (0, width - 1), (n - 1, width - 1)}
    else:
        corners = {(0, 0), (n - 1, n - 1), (0, width - 1), (n - 1, n + 2)}
    removed = set(corners)
    for col in (n, n + 1):
        for r in range(n):
            if not (corridor and r == row):
                removed.add((r, col))
    return domino(n, width, tuple(sorted(removed)))


def random_holes(n: int, k: int, rng) -> Puzzle:
    """n×n-Brett, dem je Farbe `k` zufällige Felder fehlen (farblich also immer ausgeglichen, wenn n gerade ist). Gezogen
    wird erst für Farbe 0, dann für Farbe 1, je durch Mischen der Felder in spaltenweiser Folge (`rng.shuffle`)."""
    if n < 2 or not 0 <= k <= (n * n) // 2:
        raise ValueError("k muss zwischen 0 und der halben Feldzahl liegen")
    every = [(r, c) for c in range(n) for r in range(n)]
    removed = []
    for value in (0, 1):
        side = [cell for cell in every if color(cell) == value]
        rng.shuffle(side)
        removed += side[:k]
    return domino(n, n, tuple(removed))


def renumbered(puzzle: Puzzle, seed: int) -> Puzzle:
    """Dasselbe Brett mit zufällig neu nummerierten Items (SplitMix64 mit `seed`); die Optionen behalten ihre Folge."""
    order = list(range(puzzle.problem.n_items))
    SplitMix64(seed).shuffle(order)
    problem = renumber_items(puzzle.problem, order)
    return Puzzle(problem, puzzle.kind, puzzle.rows, puzzle.cols, tuple(puzzle.cells[old] for old in order))


# ------------------------------------------------------------------------------------------------------------- Graphen

def graph_problem(n_vertices: int, edges: Sequence[tuple[int, int]]) -> Problem:
    """Überdeckung mit Zweiermengen auf einem beliebigen Graphen: Items = Ecken, Optionen = Kanten (perfekte Paarung)."""
    names = tuple(f"E{i}" for i in range(n_vertices))
    return Problem(names, n_vertices, tuple(tuple(sorted(edge)) for edge in edges))
