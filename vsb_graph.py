"""Matching, Hall-Menge und das Zertifikat in ±1 (nur Standardbibliothek).

Eine Dominopflasterung ist ein perfektes Matching im Feldergraphen; er ist bipartit (die beiden Schachbrettfarben). Gibt es
eine Menge S einer Farbe, deren Nachbarfelder N(S) weniger sind als S, so gibt es keine Pflasterung (Hall). Als Gewicht
y = +1 auf S, -1 auf N(S) und 0 sonst ist das ein ganzzahliges Farkas-Zertifikat: jede Option hat y(a) + y(b) <= 0,
die Summe aller y ist |S| - |N(S)| > 0, also hat A x = 1 mit x >= 0 keine Lösung."""

from __future__ import annotations

from typing import NamedTuple, Sequence

from vsb_board import Cell, color, neighbors
from vsb_core import Problem


def augment(cell: Cell, present, partner: dict, seen: set) -> bool:
    """Sucht von `cell` (Farbe der Suchseite) einen verbessernden Weg und schaltet ihn um; `partner`: Gegenfeld -> Feld."""
    for other in neighbors(cell, present):
        if other not in seen:
            seen.add(other)
            if other not in partner or augment(partner[other], present, partner, seen):
                partner[other] = cell
                return True
    return False


def max_matching(cells: Sequence[Cell], side: int = 0) -> dict:
    """Größtes Matching nach Kuhn von den Feldern der Farbe `side` aus; Ergebnis: Feld der anderen Farbe -> Partner."""
    present = set(cells)
    partner: dict = {}
    for cell in cells:
        if color(cell) == side:
            augment(cell, present, partner, set())
    return partner


class Witness(NamedTuple):
    """Verletzung der Hall-Bedingung: S (Felder einer Farbe) hat nur die Nachbarfelder `neighbors`."""

    s: tuple
    neighbors: tuple
    side: int


def alternating_set(start: Cell, present, partner: dict) -> tuple[set, set]:
    """Alle von `start` aus über abwechselnd freie und gepaarte Kanten erreichbaren Felder: (S, N(S))."""
    inside, outside, stack = {start}, set(), [start]
    while stack:
        cell = stack.pop()
        for other in neighbors(cell, present):
            if other not in outside:
                outside.add(other)
                if other not in partner:
                    raise ValueError("es gibt einen verbessernden Weg: das Matching ist nicht größtmöglich")
                if partner[other] not in inside:
                    inside.add(partner[other])
                    stack.append(partner[other])
    return inside, outside


def hall_witness(cells: Sequence[Cell]) -> Witness | None:
    """Eine Menge S mit weniger Nachbarn als Feldern, oder None, wenn jedes Feld gepaart ist. Gestartet wird beim ersten
    ungepaarten Feld (Farbe 0 vor Farbe 1, darin in der Item-Folge); es entsteht dann |S| = |N(S)| + 1."""
    present = set(cells)
    for side in (0, 1):
        partner = max_matching(cells, side)
        paired = set(partner.values())
        for cell in cells:
            if color(cell) == side and cell not in paired:
                inside, outside = alternating_set(cell, present, partner)
                order = {c: i for i, c in enumerate(cells)}
                return Witness(tuple(sorted(inside, key=order.__getitem__)),
                               tuple(sorted(outside, key=order.__getitem__)), side)
    return None


def has_perfect_matching(cells: Sequence[Cell]) -> bool:
    """Gibt es eine Pflasterung? (Matching deckt alle Felder.)"""
    zeros = sum(1 for cell in cells if color(cell) == 0)
    return 2 * zeros == len(cells) and len(max_matching(cells, 0)) == zeros


# ---------------------------------------------------------------------------------------------------------- Zertifikat

def hall_weights(cells: Sequence[Cell], witness: Witness) -> list[int]:
    """y je Item (Feld): +1 auf S, -1 auf N(S), sonst 0."""
    inside, outside = set(witness.s), set(witness.neighbors)
    return [1 if cell in inside else -1 if cell in outside else 0 for cell in cells]


def color_weights(cells: Sequence[Cell]) -> list[int]:
    """Farbargument als y: +1 auf der Farbe mit mehr Feldern, -1 auf der anderen (bei Gleichstand ist Farbe 0 die +1)."""
    zeros = sum(1 for cell in cells if color(cell) == 0)
    major = 0 if 2 * zeros >= len(cells) else 1
    return [1 if color(cell) == major else -1 for cell in cells]


class Check(NamedTuple):
    """Ergebnis der ganzzahligen Prüfung eines Zertifikats."""

    option_sums: tuple      # je Option die Summe y über ihre Items
    worst: int              # größte dieser Summen (für ein Zertifikat <= 0; ohne Optionen 0)
    total: int              # Summe aller y (für ein Zertifikat > 0)

    @property
    def valid(self) -> bool:
        """Beweist y, dass A x = 1 mit x >= 0 keine Lösung hat?"""
        return self.worst <= 0 and self.total > 0


def check_certificate(problem: Problem, y: Sequence[int]) -> Check:
    """Prüft y gegen jede Option, rein ganzzahlig: y^T a <= 0 je Option und y^T 1 > 0. Nur für Probleme ohne sekundäre
    Items (dort steht rechts überall 1)."""
    if len(y) != problem.n_items or problem.n_primary != problem.n_items:
        raise ValueError("y braucht einen Wert je primärem Item")
    sums = tuple(sum(y[i] for i in option) for option in problem.options)
    return Check(sums, max(sums, default=0), sum(y))
