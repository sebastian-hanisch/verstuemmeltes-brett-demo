"""Aufgabenbauer (nur Standardbibliothek und `vsb_core`), hier vor allem die Dominobretter und das Umnummerieren der Items.

Herkunft: Kopie von `axu_instanzen.py` der algorithmus-x-demo (https://github.com/sebastian-hanisch/algorithmus-x-demo). Nach diesem
Modulkopf ist die Datei wörtlich gleich bis auf die Importzeile mit dem Präfix; `tests/test_kopien.py` prüft das, wenn die Quelle
neben diesem Repo liegt.

Domino: Felder spaltenweise nummeriert; je Feld erst die Option nach unten, dann die nach rechts."""

from __future__ import annotations

from dataclasses import dataclass

from vsb_core import Problem, make_problem


@dataclass(frozen=True)
class Puzzle:
    """Eine Aufgabe mit der Zuordnung ihrer Items zum Brett."""

    problem: Problem
    kind: str                                  # "matrix", "polyomino", "domino" oder "queens"
    rows: int = 0
    cols: int = 0
    cells: tuple[tuple[int, int], ...] = ()    # Item -> (Zeile, Spalte) für Brett-Items (die ersten len(cells) Items)
    pieces: tuple[str, ...] = ()               # Teilnamen (Items nach den Feldern)

    def option_cells(self, option: int) -> tuple[tuple[int, int], ...]:
        """Die Felder, die eine Option belegt (bei den Damen das eine Damenfeld)."""
        if self.kind == "queens":
            return (divmod(option, self.cols),)
        return tuple(self.cells[i] for i in self.problem.options[option] if i < len(self.cells))

    def option_piece(self, option: int) -> str:
        """Der Teilname einer Polyomino-Option."""
        return self.pieces[self.problem.options[option][-1] - len(self.cells)]


# ------------------------------------------------------------------------------------------------------------ Handmatrix

HAND_ITEMS = "ABCDEF"
HAND_OPTIONS = ("AB", "AC", "AD", "AE", "BC", "DF", "EF")


def handmatrix() -> Puzzle:
    """Die Handmatrix: sechs Items, sieben Optionen O1 bis O7."""
    return Puzzle(make_problem(tuple(HAND_ITEMS), (), tuple(tuple(o) for o in HAND_OPTIONS)), "matrix")


# ------------------------------------------------------------------------------------------------------------- Polyominos

def parse_shape(shape: str) -> tuple[tuple[int, int], ...]:
    """Form als Zeilen aus X und Punkt, durch Leerzeichen getrennt ("XXX X.." = L-Tetromino)."""
    return tuple((r, c) for r, row in enumerate(shape.split()) for c, ch in enumerate(row) if ch == "X")


def orientations(shape: str) -> tuple[tuple[tuple[int, int], ...], ...]:
    """Alle verschiedenen Lagen (Drehungen und Spiegelungen), nach oben links geschoben, in sortierter Folge."""
    found = set()
    for mirrored in (False, True):
        cells = [(r, -c) if mirrored else (r, c) for r, c in parse_shape(shape)]
        for _ in range(4):
            cells = [(c, -r) for r, c in cells]
            top = min(r for r, _ in cells)
            left = min(c for _, c in cells)
            found.add(tuple(sorted((r - top, c - left) for r, c in cells)))
    return tuple(sorted(found))


def placements(rows: int, cols: int, lage) -> tuple[tuple[tuple[int, int], ...], ...]:
    """Alle Verschiebungen einer Lage auf das Rechteck, erst nach Ankerzeile, dann nach Ankerspalte."""
    height = max(r for r, _ in lage) + 1
    width = max(c for _, c in lage) + 1
    return tuple(tuple((r0 + r, c0 + c) for r, c in lage) for r0 in range(rows - height + 1) for c0 in range(cols - width + 1))


def polyomino(rows: int, cols: int, shapes: dict[str, str], one_lage: tuple[str, ...] = (), numbering: str = "columns") -> Puzzle:
    """Pflasterung eines Rechtecks, jedes Teil genau einmal. `one_lage`: diese Teile bekommen nur ihre erste Lage."""
    if numbering == "columns":
        cells = tuple((r, c) for c in range(cols) for r in range(rows))
    elif numbering == "rows":
        cells = tuple((r, c) for r in range(rows) for c in range(cols))
    else:
        raise ValueError(f"unbekannte Nummerierung {numbering}")
    number = {cell: i for i, cell in enumerate(cells)}
    names = tuple(shapes)
    options = []
    for k, name in enumerate(names):
        lagen = orientations(shapes[name])
        if name in one_lage:
            lagen = lagen[:1]
        for lage in lagen:
            for placed in placements(rows, cols, lage):
                options.append(tuple(sorted(number[cell] for cell in placed)) + (len(cells) + k,))
    items = tuple(f"Z{r + 1}S{c + 1}" for r, c in cells) + tuple(f"Teil {name}" for name in names)
    return Puzzle(Problem(items, len(items), tuple(options)), "polyomino", rows, cols, cells, names)


SHAPES_2X4 = {"1": "X", "L": "XX X.", "M": "XXX X.."}  # Monomino, L-Tromino, L-Tetromino
PENTOMINOES = {
    "F": ".XX XX. .X.", "I": "XXXXX", "L": "XXXX X...", "N": "XX.. .XXX", "P": "XXX XX.",
    "T": "XXX .X. .X.", "U": "X.X XXX", "V": "X.. X.. XXX", "W": "X.. XX. .XX",
    "X": ".X. XXX .X.", "Y": "XXXX .X..", "Z": "XX. .X. .XX",
}
SHAPES_3X5 = {name: PENTOMINOES[name] for name in ("L", "T", "Y")}


def pentomino(rows: int, cols: int, fix_v: bool = True, numbering: str = "columns") -> Puzzle:
    """Die zwölf Pentominos (alphabetisch) auf einem Rechteck mit 60 Feldern. `fix_v`: das V-Teil bekommt nur seine erste Lage;
    auf den vier nicht quadratischen 60er-Rechtecken bricht das die vier Brettsymmetrien."""
    if rows * cols != 60:
        raise ValueError("die zwölf Pentominos belegen genau 60 Felder")
    return polyomino(rows, cols, PENTOMINOES, ("V",) if fix_v else (), numbering)


# ---------------------------------------------------------------------------------------------------------------- Domino

def domino(rows: int, cols: int, removed: tuple[tuple[int, int], ...] = ()) -> Puzzle:
    """Dominopflasterung eines Bretts, dem die Felder `removed` fehlen."""
    cells = tuple((r, c) for c in range(cols) for r in range(rows) if (r, c) not in set(removed))
    number = {cell: i for i, cell in enumerate(cells)}
    options = []
    for r, c in cells:
        for other in ((r + 1, c), (r, c + 1)):
            if other in number:
                options.append((number[(r, c)], number[other]))
    items = tuple(f"Z{r + 1}S{c + 1}" for r, c in cells)
    return Puzzle(Problem(items, len(items), tuple(options)), "domino", rows, cols, cells)


# ---------------------------------------------------------------------------------------------------------------- Damen

def queens(n: int) -> Puzzle:
    """n Damen: Reihen und Spalten primär, beide Diagonalenfamilien sekundär."""
    primary = [f"R{r + 1}" for r in range(n)] + [f"S{c + 1}" for c in range(n)]
    secondary = [f"A{s}" for s in range(2 * n - 1)] + [f"B{d}" for d in range(2 * n - 1)]
    options = [(f"R{r + 1}", f"S{c + 1}", f"A{r + c}", f"B{r - c + n - 1}") for r in range(n) for c in range(n)]
    return Puzzle(make_problem(primary, secondary if n else (), options), "queens", n, n)


# ------------------------------------------------------------------------------------------------------------ Umstellen

def shuffled_options(problem: Problem, rng) -> Problem:
    """Dieselben Optionen in zufälliger Folge (`rng` braucht `shuffle`)."""
    options = list(problem.options)
    rng.shuffle(options)
    return Problem(problem.items, problem.n_primary, tuple(options))


def renumber_items(problem: Problem, order: list[int]) -> Problem:
    """Neue Item-Nummern: das alte Item `order[k]` wird Item k. Primäre und sekundäre bleiben je unter sich."""
    if sorted(order) != list(range(problem.n_items)) or any((old < problem.n_primary) != (new < problem.n_primary)
                                                           for new, old in enumerate(order)):
        raise ValueError("order muss primäre und sekundäre Items je unter sich umstellen")
    new_number = {old: new for new, old in enumerate(order)}
    return Problem(tuple(problem.items[old] for old in order), problem.n_primary,
                   tuple(tuple(sorted(new_number[i] for i in option)) for option in problem.options))


def shuffled_items(problem: Problem, rng) -> Problem:
    """Zufällige neue Nummern, erst für die primären, dann für die sekundären Items."""
    primary = list(range(problem.n_primary))
    secondary = list(range(problem.n_primary, problem.n_items))
    rng.shuffle(primary)
    rng.shuffle(secondary)
    return renumber_items(problem, primary + secondary)
